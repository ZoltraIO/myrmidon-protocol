#!/usr/bin/env python3
"""Read-only liveness probe for an in-flight EXP-013 paid draw.  $0.00, no key, no network.

WHY THIS EXISTS (found live, 2026-09-13 12:33 EDT):

    `C1_field` draw 3 sat in a single `poll()` syscall on an established TLS socket for 45+
    minutes.  Two readings of the same facts point opposite ways:

      * "hung"    — 45 min on one call, ~0 CPU, no output, no counter, no ledger line.
      * "slow"    — the run's local TCP port had *changed* between two spot checks
                    (52216 -> 54284), i.e. at least one call had completed and a new request
                    was open.

    Telling those apart by hand cost a `sample`, three `lsof` calls and a `ps` archaeology
    session -- and the wrong call is expensive in both directions.  Killing a live draw throws
    away a billed attempt; leaving a truly dead one in place blocks the whole phase behind the
    driver's own safety cap (`RUN_CAP_S` = 3 h, `drive_exp013.py`).

WHAT IT DOES: answers "is the paid draw alive, and is it *moving*?" in a couple of seconds.
It observes only:

  1. the driver (pid file + liveness + last log lines),
  2. the in-flight runner child (argv, elapsed, cumulative CPU time),
  3. the child's own TCP connections, sampled `--samples` times `--interval` s apart
     (a *new peer/port* between samples is positive evidence of a completed call; CPU time
     growth is weaker secondary evidence),
  4. the announced attempt's state on disk (counter + the runner's OWN spend arithmetic,
     never re-derived here).

It writes nothing.  It never touches the ledger, the counters, the runner or the driver -- so
it can be run at any moment, including while money is in flight, without invalidating the dry
receipt (`run_exp013.py` + `diag_exp013.py` are the only hashed instruments).

Exit codes:  0 = no live run / the live run is progressing
             3 = a live run looks STALLED (worth a look; still `$0.00` to check)
             4 = live run gone but the announced attempt is unreconciled (the next live run
                 will refuse until it is settled)

REPAIRED 2026-09-14 05:0x EDT (found live during R4 draw 14 attempt 3): the `--spend` reading
printed `spend: None (None)` for EVERY in-flight draw.  It was not a broken read: while an
attempt is announced and not yet closed the runner refuses to name a number and prints
`effective spend: NOT COMPUTABLE ...`, and the first cut of this probe only looked for a `$`
after the phrase.  A refusal is now its own named reading (`unreconciled` + `unclosed`), can
never render as `None`, and both shapes are pinned in `--selftest` against the runner's real
output text.  Read-only: nothing here writes, and `run_exp013.py` / `diag_exp013.py` are the
only hashed instruments, so this file can be repaired mid-flight without touching the dry
receipt.

Usage:  python3 scripts/probe_live_run.py [--samples 3] [--interval 6] [--spend]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
EXP = LAB / "experiments" / "EXP-013"
PROBES = EXP / "probes"
CTR = EXP / "counters"
RUNNER = LAB / "scripts" / "run_exp013.py"
PIDFILE = PROBES / "driver.pid"
DRIVER_LOG = PROBES / "driver.log"
SPEND_LEDGER = EXP / "spend_ledger.jsonl"

CHILD_RE = re.compile(r"(?P<path>[^\s]*run_exp013\.py)\s+(?P<arm>\S+)\s+(?P<draw>\d+)")


def run(cmd, timeout=30) -> str:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (out.stdout or "") + (out.stderr or "")
    except Exception as exc:                                      # never fatal for a probe
        return f"<probe: {type(exc).__name__}: {exc}>"


def alive(pid) -> bool:
    try:
        os.kill(int(pid), 0)
    except (ProcessLookupError, ValueError, TypeError):
        return False
    except PermissionError:
        return True
    return True


def read_json(p: Path):
    try:
        return json.loads(p.read_text())
    except Exception:
        return None


def _parse_leader(txt: str) -> dict:
    """Pure: '48:27 0:00.79 0.0' -> the three readings, named. Elapsed is separated out on
    purpose -- it advances no matter what the process is doing, so it can never be the
    progress signal (the first cut of this probe compared the whole line and reported
    LIVE-PROGRESSING for a process that had done nothing but wait; an instrument that agrees
    by accident is worse than no instrument)."""
    f = txt.split()
    return {"etime": f[0] if f else "?",
            "cpu": f[1] if len(f) > 1 else "?",
            "pct": f[2] if len(f) > 2 else "?"}


def leader(pid: int) -> dict:
    """The child's live `ps` readings, via the pure parser above."""
    return _parse_leader(run(["ps", "-p", str(pid), "-o", "etime=,time=,%cpu="]))


def _parse_peers(txt: str) -> list[str]:
    """Pure: lsof output -> sorted 'localport->peerport' strings."""
    peers = []
    for line in txt.splitlines():
        m = re.search(r"TCP\s+(?P<local>\S+)->(?P<peer>\S+)", line)
        if m:
            lp = m.group("local").rsplit(":", 1)[-1]
            pp = m.group("peer").rsplit(":", 1)[-1]
            peers.append(f"{lp}->{pp}")
    return sorted(set(peers))


def _parse_descendants(txt: str, parent: int) -> list[dict]:
    """Pure: `ps` lines -> the parent's live children ('<pid>:<etime>:<cpu>:<cmd head>').  A live
    child IS the missing liveness signal: the runner spends whole minutes inside one worker
    tool-call (pytest), during which it holds no socket and burns no CPU, so a socket-only probe
    calls a working draw dead."""
    kids = []
    for line in txt.splitlines():
        f = line.split(None, 4)
        if len(f) < 5 or f[1] != str(parent):
            continue
        try:
            kids.append({"pid": int(f[0]), "etime": f[2], "cpu": f[3],
                         "cmd": f[4][:70]})
        except (ValueError, IndexError):
            continue
    return sorted(kids, key=lambda k: k["pid"])


def tcp_peers(pid: int) -> list[str]:
    """The child's established TCP peers (lsof, ~ms). A *new* peer between samples means a
    request finished and another opened -- weak but real evidence of movement."""
    return _parse_peers(run(["lsof", "-nP", "-p", str(pid), "-a", "-i", "TCP"]))


def descendants(pid: int) -> list[dict]:
    """The runner's live children (`ps -Ao pid=,ppid=,etime=,time=,command=`), parsed purely."""
    return _parse_descendants(run(["ps", "-Ao", "pid=,ppid=,etime=,time=,command="]), pid)


def _parse_child(line: str) -> dict | None:
    """Pure: one `ps -Ao pid=,ppid=,etime=,command=` line -> the runner's identity, or None."""
    m = CHILD_RE.search(line)
    if not m:
        return None
    head = line[: m.start("path")].split()
    if len(head) < 3:
        return None
    try:
        return {"pid": int(head[0]), "ppid": int(head[1]), "elapsed": head[2],
                "arm": m.group("arm"), "draw": int(m.group("draw"))}
    except ValueError:
        return None


def find_child() -> dict | None:
    """The in-flight runner, from `ps` argv (the driver runs it as a direct child)."""
    for line in run(["ps", "-Ao", "pid=,ppid=,etime=,command="]).splitlines():
        child = _parse_child(line)
        if child:
            return child
    return None


def _elapsed_s(txt: str) -> int:
    """Pure: `ps` etime ('53', '02:32', '01:00:43', '3-04:28:00') -> seconds. -1 if unreadable."""
    try:
        days = 0
        if "-" in txt:
            d, txt = txt.split("-", 1)
            days = int(d)
        parts = [int(p) for p in txt.split(":")]
        if len(parts) == 1:
            s = parts[0]
        elif len(parts) == 2:
            s = parts[0] * 60 + parts[1]
        else:
            s = parts[0] * 3600 + parts[1] * 60 + parts[2]
        return days * 86400 + s
    except (ValueError, IndexError):
        return -1


def _verdict(peer_sets: list[tuple], kid_sets: list[tuple], l0: dict, l1: dict) -> tuple[str, bool, bool, bool]:
    """Pure: (verdict, peer_set_changed, kids_changed, cpu_moved). Movement = any one signal;
    the caller prints all three so a quiet verdict can never be read as proof of a hang."""
    changed = len(set(peer_sets)) > 1
    kids_changed = len(set(kid_sets)) > 1
    cpu_moved = (l0["cpu"] != l1["cpu"]) or (l0["pct"] != l1["pct"])
    verdict = "LIVE-PROGRESSING" if (changed or kids_changed or cpu_moved) else "LIVE-QUIET"
    return verdict, changed, kids_changed, cpu_moved


def selftest() -> int:
    """The instrument's own proof: it must say PROGRESSING when a signal moves and QUIET when
    none does, it must recognise the runner's argv and not the driver's, and it must render the
    spend reading's three states (a number / a named refusal / nothing printed) distinctly.

    The old pass line claimed `13 pure checks` while the function actually held 17 assertions --
    a stale number is a small lie in the same family as the `None` this repair removed, so the
    count claim is gone and each check now names itself by failing."""
    problems = []
    if _parse_leader("48:27 0:00.79 0.0") != {"etime": "48:27", "cpu": "0:00.79", "pct": "0.0"}:
        problems.append("leader parsing")
    if _parse_leader("") != {"etime": "?", "cpu": "?", "pct": "?"}:
        problems.append("leader parsing (empty)")
    lsof_line = ("Python  60268 calebkotz    7u  IPv6 0x8ad7 0t0  TCP "
                 "[2601:408::1]:54284->[2606:4700::6812:373]:443 (ESTABLISHED)")
    if _parse_peers(lsof_line) != ["54284->443"]:
        problems.append("peer parsing")
    if _parse_peers("Python  1 u IPv6 x 0t0 TCP [::1]:52216->[::1]:443 (ESTABLISHED)\n"
                    "Python  1 u IPv6 x 0t0 TCP [::1]:52216->[::1]:https (ESTABLISHED)") \
            != ["52216->443", "52216->https"]:
        problems.append("peer parsing (service-name port kept as the OS printed it)")
    if _parse_peers("") != []:
        problems.append("peer parsing (empty)")
    mine = _parse_child(" 60268 33695    48:19 python3 scripts/run_exp013.py C1_field 3")
    theirs = _parse_child(" 33695     1  01:03:09 python3 scripts/drive_exp013.py --phase b1")
    if not (mine and mine["pid"] == 60268 and mine["arm"] == "C1_field" and mine["draw"] == 3):
        problems.append("child parsing (runner)")
    if theirs is not None:
        problems.append("child parsing (the DRIVER must not read as an in-flight runner)")
    if _parse_child(" 1 0 00:01 /sbin/launchd") is not None:
        problems.append("child parsing (unrelated process)")
    same = (("52216->443",), ("52216->443",))
    if _verdict(same, ((), ()), {"cpu": "0:00.79", "pct": "0.0"},
                {"cpu": "0:00.79", "pct": "0.0"})[0] != "LIVE-QUIET":
        problems.append("verdict: identical readings must be QUIET")
    if _verdict((("52216->443",), ("54284->443",)), ((), ()),
                {"cpu": "0:00.72", "pct": "0.0"},
                {"cpu": "0:00.76", "pct": "0.0"})[0] != "LIVE-PROGRESSING":
        problems.append("verdict: a new peer is movement")
    if _verdict(same, ((), (21600,)), {"cpu": "0:00.72", "pct": "0.0"},
                {"cpu": "0:00.72", "pct": "0.0"})[0] != "LIVE-PROGRESSING":
        problems.append("verdict: a worker tool-call starting is movement")
    if _verdict(same, ((), ()), {"cpu": "0:00.72", "pct": "0.0"},
                {"cpu": "0:01.40", "pct": "0.0"})[0] != "LIVE-PROGRESSING":
        problems.append("verdict: cpu growth is movement")
    if _verdict(same, ((), ()), {"cpu": "0:00.79", "pct": "0.0"},
                {"cpu": "0:00.79", "pct": "12.5"})[0] != "LIVE-PROGRESSING":
        problems.append("verdict: %cpu is movement")
    kids = _parse_descendants(
        "21600 60268          00:53   0:00.11 /usr/bin/python -m pytest check/spec_j1a2.py -q\n"
        "    1     0  3-04:28:00   0:00.00 /sbin/launchd\n"
        "60268 33695          56:41   0:00.87 python3 scripts/run_exp013.py C1_field 3", 60268)
    if len(kids) != 1 or kids[0]["pid"] != 21600 or "pytest" not in kids[0]["cmd"]:
        problems.append("descendant parsing (child found, unrelated processes skipped)")
    if _parse_descendants("", 60268) != []:
        problems.append("descendant parsing (empty)")
    if not (_elapsed_s("53") == 53 and _elapsed_s("02:32") == 152
            and _elapsed_s("01:00:43") == 3643
            and _elapsed_s("3-04:28:00") == 3 * 86400 + 4 * 3600 + 28 * 60):
        problems.append("elapsed parsing")
    if _elapsed_s("bogus") != -1:
        problems.append("elapsed parsing (unreadable input)")
    # -- the spend reading: a refusal is the NORMAL in-flight state and must never read as None.
    # Fixture text is the runner's own output, copied from the live draw this repair was found on.
    in_flight = ("EXP-013 spend — stop-line $1.40 (brief section 9)\n"
                 "  ledger: 158 entries, recorded $0.384245, reconciled $0.040200, "
                 "unreconciled attempts 1 [('R4', 14, 3)]\n"
                 "  effective spend: NOT COMPUTABLE while an attempt is unreconciled — REFUSING "
                 "to compute spend: 1 announced attempt(s) never closed [('R4', 14, 3)] — their "
                 "cost is unknown until it is recorded explicitly:\n")
    in_flight += ("  ! the ledger's recorded sum ($0.384245) disagrees with the records' own "
                  "reported cost ($0.380569)\n")
    p = _parse_spend(in_flight)
    if not (p["unreconciled"] and p["effective_usd"] is None
            and p["unclosed"] == "[('R4', 14, 3)]" and p["raw_tail"]):
        problems.append("spend parsing (an in-flight refusal must be NAMED, not dropped)")
    if "None" in _spend_line(p) or "NOT COMPUTABLE" not in _spend_line(p):
        problems.append("spend rendering (a refusal must never render as None)")
    clean = ("EXP-013 spend — stop-line $1.40 (brief section 9)\n"
             "  effective spend $0.424445 -> 30.32% of the stop-line\n")
    c = _parse_spend(clean)
    if not (c["effective_usd"] is not None and abs(c["effective_usd"] - 0.424445) < 1e-9
            and c["stop_line_pct"] == "30.32% of the stop-line" and not c["unreconciled"]):
        problems.append("spend parsing (a clean reading)")
    if not _spend_line(c).startswith("$0.424445"):
        problems.append("spend rendering (a clean reading must print the number)")
    empty = _parse_spend("")
    if empty["effective_usd"] is not None or empty["unreconciled"]:
        problems.append("spend parsing (empty input)")
    if "UNAVAILABLE" not in _spend_line(empty):
        problems.append("spend rendering (three states must be distinguishable)")
    if len({_spend_line(_parse_spend(in_flight)), _spend_line(c), _spend_line(empty)}) != 3:
        problems.append("spend rendering (the three states must render three different lines)")
    print("PROBE SELF-TEST: " + ("OK — parsers (leader/peers/children/elapsed/spend), the verdict "
                                 "map and the spend rendering each pinned by their own fixtures"
                                 if not problems else "FAILED: " + "; ".join(problems)))
    return 0 if not problems else 1


def _parse_spend(txt: str) -> dict:
    """Pure: the runner's own `--spend` output -> the reading, with a REFUSAL NAMED.

    Two shapes exist and they mean different things:

      * `effective spend $0.424445 -> 30.32% of the stop-line`                    (a real number)
      * `effective spend: NOT COMPUTABLE while an attempt is unreconciled — REFUSING to compute
        spend: 1 announced attempt(s) never closed [('R4', 14, 3)] — ...`

    The second is the NORMAL state during a live draw (the in-flight attempt is announced and not
    yet closed, so the runner declines to name a number).  The first cut of this probe looked only
    for a `$` after the phrase, so that state printed as `None` — indistinguishable from a broken
    read, in exactly the moment the probe is most used.  A refusal is now its own reading."""
    out = {"effective_usd": None, "stop_line_pct": None, "unreconciled": False,
           "refusal": None, "unclosed": None, "raw_tail": []}
    for line in txt.splitlines():
        s = line.strip()
        if s.startswith("effective spend"):
            if "NOT COMPUTABLE" in s:
                out["unreconciled"] = True
                out["refusal"] = s.split("NOT COMPUTABLE", 1)[1].lstrip(" :\u2014-").strip()
            elif "$" in s:
                try:
                    out["effective_usd"] = float(s.split("$", 1)[1].split()[0])
                except (IndexError, ValueError):
                    pass
                if "->" in s:
                    out["stop_line_pct"] = s.split("->", 1)[1].strip()
        if s.startswith("!") and "recorded sum" in s:
            out["raw_tail"].append(s)
        if out["unclosed"] is None and "never closed" in s:
            m = re.search(r"never closed\s*(\[[^\]]*\])", s)
            if m:
                out["unclosed"] = m.group(1)
    return out


def _spend_line(sp: dict) -> str:
    """Pure: one line for the spend reading.  A refusal is NEVER rendered as `None`; the three
    states (a number / a refusal / nothing printed at all) each say which one they are."""
    if sp.get("unreconciled"):
        return ("NOT COMPUTABLE — the ledger still holds an announced attempt that has not closed"
                + (f" {sp['unclosed']}" if sp.get("unclosed") else "")
                + "; the number returns when that attempt closes (or --reconcile-spend settles it)"
                + (f" :: {sp['refusal'][:120]}" if sp.get("refusal") else ""))
    if sp.get("effective_usd") is None:
        return "UNAVAILABLE — the runner printed no effective-spend line (read its raw output)"
    return f"${sp['effective_usd']:.6f} ({sp.get('stop_line_pct')})"


def _report_spend(sp: dict) -> None:
    """Print the spend reading and, when present, the runner's own standing warning."""
    ev = sp.get("last_ledger_event")
    print(f"  spend: {_spend_line(sp)}" + (f"  last ledger event: {ev}" if ev else ""))
    for w in sp.get("raw_tail", [])[:1]:
        print(f"  warn| {w[:200]}")


def spend_readings() -> dict:
    """The runner's OWN arithmetic (`--spend`), parsed purely, plus the ledger's last event."""
    txt = run([sys.executable, str(RUNNER), "--spend"], timeout=90)
    out = _parse_spend(txt)
    last = None
    if SPEND_LEDGER.exists():
        for ln in SPEND_LEDGER.read_text().splitlines()[-40:]:
            if ln.strip():
                last = ln
    if last:
        try:
            e = json.loads(last)
            out["last_ledger_event"] = {k: e.get(k) for k in
                                        ("event", "arm", "draw", "attempt", "at") if e.get(k) is not None}
        except json.JSONDecodeError:
            pass
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="read-only liveness probe for EXP-013 live draws")
    ap.add_argument("--samples", type=int, default=3, help="TCP peer samples (default 3)")
    ap.add_argument("--interval", type=float, default=6.0, help="seconds between samples")
    ap.add_argument("--spend", action="store_true", help="also ask the runner for its spend reading")
    ap.add_argument("--selftest", action="store_true",
                    help="prove the parsers and the verdict mapping offline ($0.00, no run needed)")
    a = ap.parse_args()
    if a.selftest:
        return selftest()

    print("EXP-013 live-run liveness probe — READ-ONLY, $0.00, no key, no network")
    print(f"  at {time.strftime('%Y-%m-%dT%H:%M:%S%z')}")

    st = read_json(PIDFILE) or {}
    dpid, phase = st.get("pid"), st.get("phase")
    driver_up = bool(dpid) and alive(dpid)
    print(f"  driver: {phase!r} pid={dpid} {'UP' if driver_up else 'NOT RUNNING'}"
          f" (started {st.get('started_at', '?')})")
    if DRIVER_LOG.exists():
        for ln in DRIVER_LOG.read_text().splitlines()[-3:]:
            print(f"  log| {ln.strip()}")

    child = find_child()
    if not child:
        print("  in-flight runner: none")
        verdict, rc = "NO-RUN", 0
        spent = spend_readings() if a.spend else {}
        if a.spend:
            _report_spend(spent)
        if spent.get("unreconciled"):
            verdict, rc = "UNRECONCILED-ATTEMPT", 4
    else:
        print(f"  in-flight runner: pid={child['pid']} (ppid={child['ppid']}) "
              f"{child['arm']} draw {child['draw']} elapsed={child['elapsed']}")
        l0 = leader(child["pid"])
        print(f"    ps: etime={l0['etime']} cpu={l0['cpu']} %cpu={l0['pct']}")
        ctr = read_json(CTR / f"{child['arm']}-draw{child['draw']:02d}.json") or {}
        print(f"    counter: status={ctr.get('status')!r} attempts={ctr.get('attempts')} "
              f"started_at={ctr.get('started_at')}")
        seen, sets, kidsets = [], [], []
        for i in range(max(1, a.samples)):
            peers = tcp_peers(child["pid"])
            kids = descendants(child["pid"])
            sets.append(tuple(peers))
            kidsets.append(tuple(k["pid"] for k in kids))
            seen.extend(peers)
            if i + 1 < max(1, a.samples):
                time.sleep(max(0.5, a.interval))
        distinct = sorted(set(seen))
        l1 = leader(child["pid"])
        kids_now = descendants(child["pid"])
        verdict, changed, kids_changed, cpu_moved = _verdict(sets, kidsets, l0, l1)
        print(f"    tcp peers over {a.samples} sample(s), {a.interval:.0f}s apart: "
              f"{distinct if distinct else 'none'}  peer_set_changed={changed}")
        print(f"    worker subprocesses: " + (", ".join(
            f"pid={k['pid']} etime={k['etime']} cpu={k['cpu']} :: {k['cmd']}"
            for k in kids_now) if kids_now else "none right now")
            + f"  kids_changed={kids_changed}")
        print(f"    cpu: {l0['cpu']} -> {l1['cpu']} (%cpu {l0['pct']} -> {l1['pct']}) "
              f"cpu_moved={cpu_moved}")
        # A live child is not "quiet": the runner is inside a worker tool call right now.  How
        # long that call has been running is the reading that matters -- the frozen plumbing
        # runs each worker subprocess under a 180 s cap, and a starved host is what pushes one
        # past it (the run is still recorded; the tool call fails).
        worst = max((_elapsed_s(k["etime"]) for k in kids_now), default=-1)
        if kids_now and worst >= 0:
            verdict = "LIVE-IN-TOOLCALL"
            rc = 0
            print(f"    the runner is inside a worker tool call: {worst}s elapsed "
                  f"(frozen cap 180s){' — OVER CAP, expect a recorded tool-call failure' if worst >= 180 else ''}")
            if worst >= 180:
                verdict, rc = "TOOLCALL-OVER-CAP", 3
        if verdict == "LIVE-PROGRESSING":
            rc = 0
        if a.spend:
            _report_spend(spend_readings())
    print(f"  VERDICT: {verdict}")
    if verdict == "LIVE-QUIET":
        print("    A quiet sample is NOT proof of a hang: a reasoning call can sit silent for")
        print("    minutes between chunks. Re-probe before concluding anything; the driver's own")
        print("    safety cap is the only thing that ends a draw, and it kills nothing on its own.")
    if child:
        print("    NOTE: a paid draw is in flight — do NOT run --dry, the fixture battery or the")
        print("    whole-corpus audits now; the frozen checker's 200 s cap is the run's, and extra")
        print("    host load is what loses paid draws (amendment-003 starvation family).")
    return rc


if __name__ == "__main__":
    sys.exit(main())
