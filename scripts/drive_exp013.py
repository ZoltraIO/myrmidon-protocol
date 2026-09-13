#!/usr/bin/env python3
"""EXP-013 phase driver — one pre-registered phase of `brief.md` section 10, run across ticks.

WHY THIS EXISTS. Phase B1 is 45 serialized runs (draws 1-15: `A0_cold`, `C1_field`, `R3`) and Phase
B2 is 15 more (`R4`, each with its recorder call); the brief's own estimate is ~11-13 h of serialized
wall-clock. An hourly tick cannot hold that, and the runner's resumable counters exist exactly so it
does not have to: this driver is a *thin loop* over `scripts/run_exp013.py <arm> <draw>` that never
runs a second driver at once, never re-runs a `done` counter, logs every run, and stops the phase the
moment the runner refuses (stop-line, unreconciled attempt, dry receipt, starvation).

WHAT IT DOES NOT DO. No thresholds, no gate math, no prompt, no physics, no new model, no new
resource: it chooses *when* each already-registered run is invoked, nothing else. It calls the runner
once per (arm, draw) — one process per run — so the counters, the spend ledger and the `REFUSING to
re-run` guard keep working exactly as they did when the runs were launched by hand. Latency honesty
(brief section 9): one driver at a time, so the arms stay serialized and `wall_clock_s` stays a
critical-path reading rather than a concurrency artifact.

DRAW ORDER IS NOT COSMETIC. `run_exp013.arm_ok` refuses a hot arm whose draw has no cold source
(brief section 4.3: one draw = four runs from ONE cold source), so `phase_plan` is draw-major and
`A0_cold d` always precedes `C1_field d` / `R3 d` / `R4 d`.

USAGE
  python3 scripts/drive_exp013.py --phase b1 --plan     # list what would run, $0.00
  python3 scripts/drive_exp013.py --status              # driver state + phase progress, $0.00
  python3 scripts/drive_exp013.py --phase b1            # detach and drive the phase
  python3 scripts/drive_exp013.py --phase b1 --foreground   # same, in this shell (debug)
  python3 scripts/drive_exp013.py --phase b2            # refuses while b1 is unfinished

Phase order is fixed by the brief: b2 may not start before b1's runs are complete ("B2 may not delay
B1's scoring", section 10).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
EXP = LAB / "experiments" / "EXP-013"
CTR = EXP / "counters"
TRAJ = EXP / "trajectories"
PROBES = EXP / "probes"
RUNNER = LAB / "scripts" / "run_exp013.py"
LOG = PROBES / "driver.log"
PIDFILE = PROBES / "driver.pid"

DRAWS_PRIMARY = 15
PHASE_ARMS = {"b1": ("A0_cold", "C1_field", "R3"), "b2": ("R4",)}
PHASE_ORDER = ("b1", "b2")

# A safety cap only: the design's own upper estimate for one colony run is 1,200 s, so this is
# 9x it. It is NOT the lab's per-call timeout (300 s, untouched) and it kills nothing on its own.
RUN_CAP_S = 3 * 3600

# The detached driver's stdout IS the log file (fd 1 -> driver.log, so an unhandled traceback is
# still recorded there); `log()` therefore stops echoing to stdout once detached, otherwise every
# line lands twice. Foreground/`--plan` runs keep the echo.
ECHO_STDOUT = True


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(msg: str) -> None:
    line = f"{now_iso()} {msg}"
    if ECHO_STDOUT:
        print(line, flush=True)
    with LOG.open("a") as fh:
        fh.write(line + "\n")


def read_json(p: Path):
    try:
        return json.loads(p.read_text())
    except Exception:
        return None


def counter_path(arm: str, draw: int) -> Path:
    return CTR / f"{arm}-draw{draw:02d}.json"


def traj_path(arm: str, draw: int) -> Path:
    return TRAJ / f"draw{draw:02d}-{arm}-J-01-attempt-2-mimo-v2.5.json"


def is_done(arm: str, draw: int) -> bool:
    c = read_json(counter_path(arm, draw))
    return bool(c and c.get("status") == "done" and traj_path(arm, draw).exists())


def phase_plan(phase: str) -> list[tuple[int, str]]:
    """Per draw: the cold source first (the hot arms need it), then the phase's arms."""
    return [(d, arm) for d in range(1, DRAWS_PRIMARY + 1) for arm in PHASE_ARMS[phase]]


def phase_complete(phase: str) -> bool:
    return all(is_done(arm, d) for d, arm in phase_plan(phase))


def live_pid():
    st = read_json(PIDFILE)
    if not st:
        return None
    try:
        os.kill(int(st.get("pid", -1)), 0)
    except (ProcessLookupError, ValueError, TypeError):
        return None
    except PermissionError:
        return st
    return st


def spend_now() -> float:
    """The runner's own cumulative-spend reading (recorded + reconciled), never re-derived here."""
    out = subprocess.run([sys.executable, str(RUNNER), "--spend"], cwd=LAB,
                         capture_output=True, text=True)
    for line in out.stdout.splitlines():
        if "effective spend" in line:
            try:
                return float(line.split("$")[1].split()[0])
            except (IndexError, ValueError):
                pass
    return float("nan")


def run_one(arm: str, draw: int) -> tuple[int, str, float]:
    t0 = time.time()
    try:
        out = subprocess.run([sys.executable, str(RUNNER), arm, str(draw)], cwd=LAB,
                             capture_output=True, text=True, timeout=RUN_CAP_S)
        rc, err = out.returncode, out.stderr
    except subprocess.TimeoutExpired:
        rc, err = -9, f"driver safety cap {RUN_CAP_S}s exceeded (no per-call timeout was changed)"
    dt = time.time() - t0
    c = read_json(counter_path(arm, draw)) or {}
    log(f"RUN {arm} draw {draw}: rc={rc} {dt:.0f}s counter={c.get('status')!r} "
        f"state={c.get('checker_state')} mode={c.get('failure_mode')} "
        f"conversion={c.get('conversion')} cost=${c.get('cost_usd')}")
    if err.strip():
        for line in err.strip().splitlines()[-6:]:
            log(f"  stderr| {line}")
    return rc, err, dt


HARD_STOP = ("REFUSING a live run", "reached the pre-registered stop-line",
             "unreconciled", "dry receipt")

# A refusal that is NOT a failure. `run_exp013.py` refuses to start a run while the host is starved
# (its own measured preflight; the frozen checker exceeds its cap under that load and the run is
# billed then lost — EXP-012's amendment-003). That refusal costs $0.00 and writes nothing, so the
# driver treats it as a DEFER: it does not count toward the consecutive-failure abort, it keeps the
# same draw at the head of the queue and it sleeps before asking again. The phase therefore resumes
# by itself the moment the host is quiet, and still cannot spend while it is not.
HOST_STARVED_MARKER = "REFUSING a live run: host starved"
DRY_STALE_MARKER = "REFUSING a live run: the dry receipt predates the instruments"
DEFER_SLEEP_S = 180
DEFER_CAP_S = 6 * 3600


def runner_says_starved() -> bool:
    """Ask the runner's OWN preflight for the starvation verdict — one source of truth for the
    threshold, ~2 s, $0.00, no key, no network. Used only to skip a doomed ~200 s dry re-run."""
    try:
        out = subprocess.run(
            [sys.executable, "-c",
             "import sys; sys.path.insert(0, 'scripts'); import run_exp013 as X;"
             "print('STARVED' if X.host_starved() else 'OK')"],
            cwd=LAB, capture_output=True, text=True, timeout=60)
        return "STARVED" in (out.stdout or "")
    except Exception:
        return False


def drive(phase: str) -> int:
    plan = phase_plan(phase)
    todo = [(d, a) for d, a in plan if not is_done(a, d)]
    skipped = [f"{a} d{d}" for d, a in plan if is_done(a, d)]
    log(f"PHASE {phase}: {len(plan)} run(s) in the plan, {len(todo)} to run, "
        f"{len(skipped)} already done; spend before ${spend_now():.6f}")
    if skipped:
        log("  skipped (done counters): " + ", ".join(skipped[:20])
            + (" ..." if len(skipped) > 20 else ""))
    if not todo:
        write_summary(phase, [], skipped, time.time(), time.time())
        if phase == "b1" and phase_complete("b1"):
            log("PHASE b1 already complete.")
        return 0
    t0 = time.time()
    ran, fails, deferred_s, stale_fixes = [], 0, 0.0, 0
    i = 0
    while i < len(todo):
        d, arm = todo[i]
        rc, err, dt = run_one(arm, d)
        c = read_json(counter_path(arm, d)) or {}
        ok = c.get("status") == "done" and traj_path(arm, d).exists()
        if ok:
            fails = 0
            ran.append({"arm": arm, "draw": d, "rc": rc, "seconds": round(dt, 1),
                        "checker_state": c.get("checker_state"),
                        "failure_mode": c.get("failure_mode"),
                        "conversion": c.get("conversion"),
                        "cost_usd": c.get("cost_usd")})
            i += 1
            continue
        if HOST_STARVED_MARKER in err or DRY_STALE_MARKER in err:
            if DRY_STALE_MARKER in err:
                if runner_says_starved():
                    log(f"  STALE RECEIPT for {arm} draw {d}: the host is starved, so the zero-cost "
                        f"re-verification cannot pass (its own frozen-checker check) — deferring "
                        f"rather than spending ~200s of dry on an already-busy host.")
                else:
                    log(f"  STALE RECEIPT for {arm} draw {d}: the dry receipt predates an "
                        f"instrument edit, so it no longer covers the record path that would run. "
                        f"Re-running the zero-cost verification ($0.00, no lane key, no network)...")
                    dry = subprocess.run([sys.executable, str(RUNNER), "--dry"], cwd=LAB,
                                         capture_output=True, text=True, timeout=RUN_CAP_S)
                    dryout = (dry.stdout or "") + (dry.stderr or "")
                    if dry.returncode == 0:
                        stale_fixes += 1
                        if stale_fixes > 3:
                            write_summary(phase, ran, skipped, t0, time.time(), aborted=True,
                                          reason="the dry receipt was re-verified but the runner "
                                                 "still refused it (stale-fix loop)")
                            log(f"PHASE {phase} STOPPED: {stale_fixes} successful dry re-runs and "
                                f"the refusal persists — this needs a human, nothing was spent.")
                            return 6
                        log("  dry verification re-run: OK — retrying the same draw on a fresh "
                            "receipt.")
                        continue
                    if "HOST-STARVED" not in dryout and not runner_says_starved():
                        log(f"  the dry verification FAILED on re-run (rc={dry.returncode}) and the "
                            f"host is NOT starved — stopping the phase; nothing was spent.")
                        for line in dryout.strip().splitlines()[-6:]:
                            log(f"    dry| {line}")
                        write_summary(phase, ran, skipped, t0, time.time(), aborted=True,
                                      reason="the dry verification failed on re-run")
                        return 6
                    # A dry failure on a starved host is the `run_checker` docstring's own second
                    # timeout: the frozen checker exceeded its 200 s cap TWICE, so the traceback is
                    # bare (no HOST-STARVED token) even though the cause is the host. The runner's
                    # own preflight is the authority for the threshold, so ask it — and when it
                    # agrees, DEFER the same draw instead of stopping the phase. Nothing is spent
                    # and no key is read either way; this only decides whether the phase waits or
                    # stops. (Found live: load1 180 from unrelated `opencode` sessions, 2026-09-13.)
                    log("  the dry re-verification cannot pass while the host is starved (its own "
                        "frozen-checker check exceeded the 200 s cap twice, and the runner's "
                        "preflight agrees) — deferring.")
            deferred_s += DEFER_SLEEP_S
            log(f"  DEFERRED {arm} draw {d}: $0.00 spent, no counter, no ledger line, the same draw "
                f"stays at the head of the queue. Sleeping {DEFER_SLEEP_S}s "
                f"(deferred {deferred_s / 60:.0f} min of a {DEFER_CAP_S / 3600:.0f} h cap).")
            if deferred_s > DEFER_CAP_S:
                write_summary(phase, ran, skipped, t0, time.time(), aborted=True,
                              reason=f"host starved beyond the {DEFER_CAP_S / 3600:.0f} h deferral "
                                     f"cap; nothing spent, phase resumes on the next drive")
                log(f"PHASE {phase} STOPPED (not aborted): the host stayed starved for "
                    f"{deferred_s / 3600:.1f} h. Nothing was spent; re-run this drive when the "
                    f"host is quieter and it will pick up at {arm} draw {d}.")
                return 5
            time.sleep(DEFER_SLEEP_S)
            continue
        fails += 1
        log(f"  NO RECORD for {arm} draw {d} (counter {c.get('status')!r}) — "
            f"consecutive failures {fails}")
        if any(s in err for s in HARD_STOP) or fails >= 2:
            write_summary(phase, ran, skipped, t0, time.time(), aborted=True,
                          reason=(err.strip().splitlines()[-1] if err.strip() else "no record"))
            log(f"PHASE {phase} ABORTED after {arm} draw {d}: the runner refused or the run "
                f"produced no record. Nothing further was spent.")
            return 3
        i += 1
    write_summary(phase, ran, skipped, t0, time.time())
    log(f"PHASE {phase} COMPLETE: {len(ran)} run(s) this drive, "
        f"{len(plan) - len(todo)} already done, spend now ${spend_now():.6f}")
    return 0


def write_summary(phase: str, ran: list, skipped: list, t0: float, t1: float,
                  aborted: bool = False, reason: str = "") -> None:
    path = PROBES / f"phase_{phase}{'_ABORTED' if aborted else '_complete'}.json"
    payload = {"phase": phase, "at": now_iso(), "experiment": "EXP-013",
               "aborted": aborted, "reason": reason,
               "runs_this_drive": ran, "runs_total_this_drive": len(ran),
               "already_done_skipped": skipped, "wall_clock_s": round(t1 - t0, 1),
               "spend_after_usd": spend_now(),
               "plan": [f"{a} d{d}" for d, a in phase_plan(phase)],
               "driver": "scripts/drive_exp013.py"}
    path.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    log(f"SUMMARY written: {path.relative_to(LAB)}")


def show_status() -> int:
    st = live_pid()
    print(f"driver pidfile: {PIDFILE.relative_to(LAB)}")
    print(f"  running: {st if st else 'no live driver'}")
    for phase in PHASE_ORDER:
        plan = phase_plan(phase)
        done = [f"{a} d{d}" for d, a in plan if is_done(a, d)]
        print(f"  {phase}: {len(done)}/{len(plan)} done"
              + (" — COMPLETE" if len(done) == len(plan) else ""))
        for p in ("complete", "ABORTED"):
            f = PROBES / f"phase_{phase}_{p}.json"
            if f.exists():
                s = read_json(f) or {}
                print(f"    summary({p}): {s.get('at')} runs={s.get('runs_total_this_drive')} "
                      f"spend_after=${s.get('spend_after_usd')} reason={s.get('reason')!r}")
    print(f"  spend (runner): ${spend_now():.6f}")
    return 0


def main() -> int:
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if args[0] == "--status":
        return show_status()
    if args[0] != "--phase" or len(args) < 2:
        raise SystemExit("usage: drive_exp013.py --phase {b1|b2} [--plan|--status|--foreground]")
    phase = args[1]
    if phase not in PHASE_ARMS:
        raise SystemExit(f"unknown phase {phase!r} (phases: {'|'.join(PHASE_ARMS)})")
    flags = set(args[2:])
    unknown = flags - {"--plan", "--foreground", "--status"}
    if unknown:
        raise SystemExit(f"REFUSING unknown flag(s) {sorted(unknown)}: a phase drive takes "
                         f"--plan | --foreground only (the shape of a typo here is a spent phase)")
    if "--status" in flags:
        return show_status()
    if "--plan" in flags:
        for d, a in phase_plan(phase):
            print(f"{'done   ' if is_done(a, d) else 'TO RUN '} {a} draw {d}")
        print(f"plan lists {len(phase_plan(phase))} run(s); $0.00, nothing invoked.")
        return 0

    live = live_pid()
    if live:
        raise SystemExit(f"REFUSING to start a second driver: pid {live.get('pid')} "
                         f"(phase {live.get('phase')}, since {live.get('started_at')}) is live. "
                         f"One driver at a time keeps the arms serialized (brief section 9).")
    for earlier in PHASE_ORDER[:PHASE_ORDER.index(phase)]:
        if not phase_complete(earlier):
            raise SystemExit(f"REFUSING phase {phase}: phase {earlier} is not complete "
                             f"({sum(1 for d, a in phase_plan(earlier) if is_done(a, d))}/"
                             f"{len(phase_plan(earlier))} runs done). The brief fixes the order "
                             f"(section 10: B2 may not delay B1's scoring).")

    if "--foreground" in flags:
        PIDFILE.write_text(json.dumps({"phase": phase, "pid": os.getpid(),
                                       "started_at": now_iso(), "foreground": True}) + "\n")
        try:
            return drive(phase)
        finally:
            PIDFILE.unlink(missing_ok=True)

    # Detach: double fork + setsid, so the phase survives the tick that started it.
    if os.fork() > 0:
        os._exit(0)
    os.setsid()
    if os.fork() > 0:
        os._exit(0)
    global ECHO_STDOUT
    ECHO_STDOUT = False
    devnull = os.open(os.devnull, os.O_RDONLY)
    os.dup2(devnull, 0)
    fd = os.open(str(LOG), os.O_WRONLY | os.O_CREAT | os.O_APPEND)
    os.dup2(fd, 1)
    os.dup2(fd, 2)
    PIDFILE.write_text(json.dumps({"phase": phase, "pid": os.getpid(),
                                   "started_at": now_iso()}) + "\n")
    try:
        code = drive(phase)
    except Exception as e:  # a driver crash must be visible in the log, not silent
        log(f"DRIVER ERROR: {type(e).__name__}: {e}")
        code = 4
    finally:
        PIDFILE.unlink(missing_ok=True)
    os._exit(code)


if __name__ == "__main__":
    raise SystemExit(main())
