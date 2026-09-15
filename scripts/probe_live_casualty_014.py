#!/usr/bin/env python3
"""EXP-014 — READ-ONLY probe: the LIVE crash-site casualty trail in the spend ledger.  $0.00, no key.

WHY THIS EXISTS (the gap it reads into, 2026-09-15):

    `METHOD-004` requires every lifecycle state in the catalogue to be PROVEN by a fixture pushed
    through the experiment's own frozen gate, or by a receipt its runner wrote at $0. The state
    `TRANSPORT_OR_TIMEOUT_CASUALTY` was closed that way — eight worlds in
    `scripts/casualty_fixture_014.py` that inject the death AT THE CALL SITE and then drive the REAL
    `close_transport_casualty`. The tick that landed it wrote its own limitation into the journal:
    *"the live crash path itself is not exercised — it cannot be at $0.00. The next real provider
    death will be the first live test of the landing."*

    On 2026-09-15T19:07:51Z the provider supplied that test. `R4` draw 2, announced 18:50:30Z, died
    1042 s later inside a socket read (`TimeoutError: The read operation timed out` — the registered
    `urlopen(req, timeout=300)` per-call timeout firing) and the announced pair closed AT THE CRASH
    SITE for `$0.041004` (partial `$0.008524` of the calls that had returned + bound `$0.032480`).
    One second later `R4` draw 3 was announced — which the runner only does after `live_preflight`
    has cleared `unreconciled_block()`, so the closure is what let the phase continue.

    A live event is not a fixture: it can be observed, never re-run. This probe therefore READS the
    trail instead of asserting one, deriving everything from the ledger plus the runner's OWN
    key/role/classifier functions (imported from `run_exp014`, never re-typed here):

      * every casualty closure is a pair that had been announced first, and is closed;
      * its cost is exactly `partial + bound`, and `bound` is exactly `2 x` the largest closed unit of
        that role among the closures written BEFORE it — the rule re-derived, not read back;
      * the open set immediately AFTER the closure is empty, i.e. the guard passed at that instant;
      * no casualty ATTEMPT left a record: the newest casualty has no trajectory at all, and where a
        casualty draw does hold one today (the two 402 draws) it belongs to a later, separately
        announced attempt ordinal — never to the attempt that died;
      * the exception, rebuilt from the ledger's own string, is settled by the runner's own
        `transport_casualty` and/or `provider_envelope_014.provider_casualty`.

    It also prints the one reading no fixture can make: WHICH arm of the classifier settled each live
    death. The two 402 refusals of 15:48Z were settled by `transport_casualty`, because
    `urllib.error.HTTPError` is a subclass of `urllib.error.URLError` and that name is in the pinned
    list. That is the conservative direction and it keeps the factory resumable, but it is a PROVIDER
    REFUSAL wearing a transport label, and the record says so instead of absorbing it.

    Stated limitation, in the same spirit: `provider_casualty` is traceback-scoped BY DESIGN (it must
    place the raise inside the frozen call site), so it cannot be re-applied to a ledger string and
    is reported as `not testable from the ledger` — the envelope worlds in the kernel's fixture
    battery remain that state's evidence.

WHAT IT DOES NOT DO: no lane key, no network, no store write, no touch of the live driver or the
in-flight runner. The ledger is read as bytes and hashed, so a reader can tell whether two runs of
this probe saw the same book.

THE PROBE'S OWN FIRST DRAFT, FOUND ON ITS FIRST RUN: the record check could not tell a RE-RUN from
damage. It asked "does this casualty's draw hold a trajectory?" and the honest answer for the two 402
draws is YES — because both were re-announced as attempt 2 and completed. Grading that as a partial
record would have been a false alarm on a draw the driver resumed correctly. The check now compares
the casualty's own attempt ordinal with the counter's `attempts` ordinal, and the main record says
which route was taken. Exit non-zero on a check that a re-run trips is not a finding; it is the
probe failing, and it is recorded here rather than quietly fixed.

Exit 0 = every check passed; 1 = a check failed (a finding — read the receipt); 2 = no casualty exists
in the ledger yet (nothing to read).

Usage:  python3 scripts/probe_live_casualty_014.py [--json OTHER_PATH]
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB / "scripts"))

import run_exp014 as X           # noqa: E402  the live instrument (read-only: ledger key/role/rules)
import provider_envelope_014 as PE   # noqa: E402  the envelope classifier (read-only)

EXP = LAB / "experiments" / "EXP-014"
PROBES = EXP / "probes"
DEFAULT_RECEIPT = PROBES / "live_casualty_014.json"

CLOSURES = ("attempt_finished", "recorder_finished")
ANNOUNCEMENTS = ("attempt_started", "recorder_started")

# The class names the runner's pinned list covers, for the one fallback this probe allows: an
# exception whose arguments are not in the ledger string cannot be rebuilt faithfully, so it is
# classified BY NAME and the receipt says which route was taken. The list is a restatement of
# `run_exp014.transport_casualty`'s own tuple for that fallback only; the primary route is always
# the predicate itself, applied to a rebuilt object.
_NAME_FALLBACK = {"TimeoutError", "socket.timeout", "ConnectionError", "ConnectionResetError",
                  "BrokenPipeError", "EOFError", "SSLError", "SSLEOFError", "IncompleteRead",
                  "HTTPException", "URLError", "HTTPError", "JSONDecodeError"}


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_ledger() -> tuple[list, str, str]:
    raw = X.SPEND_LEDGER.read_bytes()
    lines = [json.loads(t) for t in raw.decode().splitlines() if t.strip()]
    for i, e in enumerate(lines, 1):
        e["_line"] = i
    return lines, hashlib.sha256(raw).hexdigest(), raw.decode()


def open_pairs(lines: list) -> list:
    """The announced-but-unclosed pairs as of the END of `lines`, reconstructed with the runner's own
    key/role functions (`ledger_key`, `ledger_role`) and its own closure semantics."""
    started, closed, legacy = {}, set(), set()
    for e in lines:
        key = X.ledger_key(e)
        ev = e.get("event")
        if ev in ANNOUNCEMENTS:
            started.setdefault(key, e)
        elif ev in CLOSURES:
            closed.add(key)
        elif ev == "reconciled":
            for k in (e.get("resolves") or []):
                k = tuple(k)
                if len(k) >= 4:
                    closed.add(k[:4])
                else:
                    legacy.add(k[:3])          # a pre-role triple closes every role under it
    return sorted(k for k in started if k not in closed and k[:3] not in legacy)


def bound_at(role: str, lines_before: list) -> tuple[float, float]:
    """`(2x the largest closed unit of `role` among `lines_before`, that unit)` — the runner's own
    rule, re-derived from the book as it stood when the closure was written."""
    same, any_ = [], []
    for e in lines_before:
        if e.get("event") not in CLOSURES or e.get("casualty"):
            continue
        c = float(e.get("cost_usd") or 0.0)
        any_.append(c)
        if X.ledger_role(e) == role:
            same.append(c)
    unit = max(same) if same else (max(any_) if any_ else 0.0)
    return round(X.CASUALTY_FACTOR * unit, 6), unit


def rebuild_exception(text: str) -> tuple[BaseException | None, str]:
    """`(exception, how)` from the ledger's own `"<Class>: <msg>"` string."""
    name, _, msg = text.partition(": ")
    name = name.strip()
    if name == "TimeoutError":
        return TimeoutError(msg), "rebuilt object"
    if name == "HTTPError":
        m = re.match(r"HTTP Error (\d+)", msg)
        return (urllib.error.HTTPError("probe://live-casualty", int(m.group(1)) if m else 0,
                                       msg, None, None),
                "rebuilt object (status read from the message)")
    if name == "KeyError":
        try:
            return KeyError(ast.literal_eval(msg)), "rebuilt object"
        except Exception:                                   # noqa: BLE001 — fall back, and say so
            return None, "class name only (args not literal)"
    return None, "class name only"


def classify(text: str) -> dict:
    """Which arm of the runner's own classifier settles this ledger exception, and how it was read."""
    exc, how = rebuild_exception(text)
    name = text.partition(": ")[0].strip()
    out = {"exception_class": name, "tested_with": how}
    if exc is not None:
        out["transport_casualty"] = bool(X.transport_casualty(exc))
        # traceback-scoped by design: an unraised exception can never satisfy it, so the reading is
        # reported as not TESTABLE here rather than as a False that would look like a verdict.
        no_tb = PE._raise_site(exc) is None                      # noqa: SLF001 — the stated reason
        out["provider_casualty"] = None if no_tb else bool(PE.provider_casualty(exc))
        out["provider_casualty_note"] = ("not testable from the ledger: provider_casualty is "
                                         "traceback-scoped and a rebuilt exception was never raised"
                                         if no_tb else "tested on the rebuilt object")
    else:
        out["transport_casualty"] = name in _NAME_FALLBACK
        out["provider_casualty"] = None
        out["provider_casualty_note"] = "not testable from the ledger (class name only)"
    settler = []
    if out["transport_casualty"]:
        settler.append("transport_casualty")
    if out["provider_casualty"]:
        settler.append("provider_envelope_014.provider_casualty")
    out["settled_by"] = settler or ["NOT SETTLED BY EITHER ARM (a finding)"]
    m = re.search(r"HTTP Error (\d+)", text)
    if m:
        out["provider_http_status"] = int(m.group(1))
        out["label_note"] = ("a PROVIDER REFUSAL (HTTP status) settled under the transport label: "
                             "urllib.error.HTTPError is a subclass of urllib.error.URLError, which is "
                             "in the pinned list")
    return out


def timestamp(e) -> str:
    return str(e.get("at") or "")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="read-only live-casualty probe (EXP-014)")
    ap.add_argument("--json", default=str(DEFAULT_RECEIPT), help="where to write the receipt")
    a = ap.parse_args(argv)

    lines, sha, _raw = read_ledger()
    checks: list[dict] = []

    def check(cid: str, ok: bool, detail: str) -> bool:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})
        return bool(ok)

    casualty_idx = [i for i, e in enumerate(lines) if e.get("casualty")]
    if not casualty_idx:
        print(f"NO CASUALTY in the ledger yet ({len(lines)} entries) — nothing to read. $0.00.")
        return 2

    casualties = []
    for i in casualty_idx:
        e = lines[i]
        role = X.ledger_role(e)
        key = X.ledger_key(e)
        ann = next((lines[j] for j in range(i) if X.ledger_key(lines[j]) == key
                    and lines[j].get("event") in ANNOUNCEMENTS), None)
        after = open_pairs(lines[:i + 1])
        nxt = next((lines[j] for j in range(i + 1, len(lines))
                    if lines[j].get("event") in ANNOUNCEMENTS), None)
        bound_derived, unit = bound_at(role, lines[:i])
        partial = float(e.get("partial_usd") or 0.0)
        cost = float(e.get("cost_usd") or 0.0)
        cost_ok = abs(cost - round(partial + bound_derived, 6)) < 1e-9
        bound_ok = abs(float(e.get("bound_usd") or 0.0) - bound_derived) < 1e-9
        cls = classify(str(e.get("exception") or ""))
        ctr_path = X.counter_path(e.get("arm"), int(e.get("draw") or 0))
        ctr = (json.loads(ctr_path.read_text()) if ctr_path.exists() else {})
        traj = X.traj_path(e.get("arm"), int(e.get("draw") or 0)).exists()
        # A trajectory is a DRAW-level artifact, and a resumable draw is normally re-run. What the
        # invariant has to exclude is a record belonging to the attempt THAT DIED — so the counter's
        # own `attempts` ordinal is read and compared, not assumed. (Found live on the first run of
        # this probe: the two 402 casualties hold trajectories today, because their draws were
        # re-announced as attempt 2 and completed; the check as first drafted could not tell that
        # apart from a partial record, and said so instead of grading a re-run as damage.)
        cas_attempt = int(e.get("attempt") or 1)
        rec_attempt = int(ctr.get("attempts") or 1)
        from_cas_attempt = bool(traj) and rec_attempt == cas_attempt
        rec = {
            "arm": e.get("arm"), "draw": e.get("draw"), "attempt": e.get("attempt"), "role": role,
            "event": e.get("event"), "at": timestamp(e), "closure_line": e.get("_line"),
            "announced_at": timestamp(ann) if ann else None,
            "announcement_line": ann.get("_line") if ann else None,
            "exception": e.get("exception"), "classifier": cls,
            "cost_usd": cost, "partial_usd": partial, "bound_usd": e.get("bound_usd"),
            "bound_basis": e.get("bound_basis"),
            "bound_reproduced_usd": bound_derived, "bound_unit_usd": unit,
            "cost_reproduced_usd": round(partial + bound_derived, 6),
            "open_pairs_after_closure": [list(k) for k in after],
            "counter_status": ctr.get("status"), "trajectory_written": traj,
            "casualty_attempt_ordinal": cas_attempt,
            "counter_attempts_ordinal": rec_attempt,
            "record_came_from_the_casualty_attempt": from_cas_attempt,
            "record_origin": (f"attempt {rec_attempt} of this draw"
                              + (" (the attempt that died)" if from_cas_attempt
                                 else " — a later, separately announced re-run")
                              if traj else "no trajectory at all"),
            "next_announcement": ({"at": timestamp(nxt), "arm": nxt.get("arm"),
                                   "draw": nxt.get("draw"), "line": nxt.get("_line")}
                                  if nxt else None),
            "checks": {
                "announced_before_closure": bool(ann),
                "pair_closed_by_this_line": True,
                "cost_is_partial_plus_bound": cost_ok,
                "bound_rule_reproduced": bound_ok,
                "guard_clear_right_after_closure": after == [],
                "next_run_announced_after": bool(nxt),
                "no_record_from_the_casualty_attempt": not from_cas_attempt,
                "settled_by_a_known_classifier_arm": cls["settled_by"][0] !=
                                                     "NOT SETTLED BY EITHER ARM (a finding)",
            },
        }
        casualties.append(rec)

    # ---- the checks, one per invariant (every casualty must satisfy every one) ----
    def all_ok(field: str) -> bool:
        return all(c["checks"][field] for c in casualties)

    check("announced_before_closure", all_ok("announced_before_closure"),
          "every casualty closed a pair that had been announced first")
    check("cost_is_partial_plus_bound", all_ok("cost_is_partial_plus_bound"),
          "every closure's cost is exactly partial_usd + the re-derived bound")
    check("bound_rule_reproduced", all_ok("bound_rule_reproduced"),
          "every closure's bound is exactly 2x the largest closed unit of its role, re-derived from "
          "the lines written BEFORE it")
    check("guard_clear_right_after_closure", all_ok("guard_clear_right_after_closure"),
          "the open set is empty immediately after every closure: the crash-site settlement is what "
          "released the guard, so the draw stayed resumable")
    check("next_run_announced_after", all_ok("next_run_announced_after"),
          "a live run was announced after every closure (the guard is not left blocking)")
    check("no_record_from_the_casualty_attempt", all_ok("no_record_from_the_casualty_attempt"),
          "no attempt that died left a record: a casualty draw may hold a trajectory ONLY from a "
          "later, separately announced attempt ordinal (the two 402 draws: attempt 2 of 2), and the "
          "newest casualty (R4 d2) has none at all — no partial record, no invented verdict")
    check("settled_by_a_known_classifier_arm", all_ok("settled_by_a_known_classifier_arm"),
          "every casualty maps onto one of the runner's own classifier arms")

    # The guard ORDER, read off `run_arm`'s own source rather than asserted: the announcement is
    # written after `live_preflight` (which calls `unreconciled_block()`), so a later announcement is
    # positive evidence that the guard passed. Read-only (`inspect`), no edit.
    import inspect
    src = inspect.getsource(X.run_arm)
    order_ok = 0 <= src.find("live_preflight(") < src.find('"attempt_started"')
    check("announcement_follows_guard_in_run_arm_source", order_ok,
          "inspect.getsource(run_arm): live_preflight(...) is called before the "
          "'attempt_started' ledger line, so an announcement written after a closure is evidence the "
          "guard passed" if order_ok else "the source order is NOT the expected one — a later "
          "announcement no longer proves the guard cleared; re-read the runner before trusting it")

    live_timeouts = [c for c in casualties
                     if c["classifier"]["exception_class"] in ("TimeoutError", "socket.timeout")]
    check("a_live_timeout_traversal_exists", bool(live_timeouts),
          f"{len(live_timeouts)} casualty closure(s) carry the timeout class: "
          + (", ".join(f"{c['arm']} d{c['draw']} at {c['at']} (${c['cost_usd']:.6f})"
                       for c in live_timeouts) if live_timeouts
             else "none — the timeout direction is still fixture-only"))

    by_class: dict[str, int] = {}
    by_settler: dict[str, int] = {}
    for c in casualties:
        by_class[c["classifier"]["exception_class"]] = by_class.get(
            c["classifier"]["exception_class"], 0) + 1
        for s in c["classifier"]["settled_by"]:
            by_settler[s] = by_settler.get(s, 0) + 1

    recorded, reconciled, open_now, detail = X.ledger_totals()
    newest = casualties[-1]
    guard_now = [list(k) for k in open_now]
    check("newest_closure_released_the_run_now_in_flight",
          bool(newest["next_announcement"]) and newest["open_pairs_after_closure"] == [],
          f"the newest closure ({newest['arm']} d{newest['draw']} at {newest['at']}) was followed by "
          f"{newest['next_announcement']} — and the ledger's own open set now holds only the attempt "
          f"in flight {guard_now}" if newest["next_announcement"] else "no later announcement found")

    all_pass = all(c["ok"] for c in checks)
    payload = {
        "probe": "live_casualty_014",
        "state": "TRANSPORT_OR_TIMEOUT_CASUALTY",
        "method": "METHOD-004",
        "experiment": "EXP-014",
        "state_question": ("Is a call that dies in transport or timeout priced and recorded at its "
                           "crash site instead of vanishing from the store?"),
        "at": now_iso(),
        "status": "OK" if all_pass else "FINDING",
        "live": True,
        "read_only": True,
        "spend_usd": 0.0,
        "network": False,
        "key_read": False,
        "ledger": {"path": str(X.SPEND_LEDGER.relative_to(LAB)), "entries": len(lines),
                   "sha256": sha},
        "readings": {
            "n_casualties": len(casualties),
            "by_exception_class": by_class,
            "by_settler": by_settler,
            "n_records_from_a_casualty_attempt": sum(1 for c in casualties
                                                     if c["record_came_from_the_casualty_attempt"]),
            "record_origins": [{"arm": c["arm"], "draw": c["draw"], "origin": c["record_origin"]}
                               for c in casualties],
            "first_transport_timeout": ({"arm": live_timeouts[0]["arm"],
                                         "draw": live_timeouts[0]["draw"],
                                         "at": live_timeouts[0]["at"],
                                         "exception": live_timeouts[0]["exception"],
                                         "cost_usd": live_timeouts[0]["cost_usd"]}
                                        if live_timeouts else None),
            "open_pairs_now": guard_now,
            "ledger_recorded_usd": round(recorded, 6),
            "ledger_reconciled_usd": round(reconciled, 6),
            "cumulative_spend_note": ("cumulative_spend() refuses while an announced attempt is in "
                                      "flight, so this probe reports the ledger's own two sums "
                                      "rather than calling it"),
            "guard_cleared_after_every_closure": all_ok("guard_clear_right_after_closure"),
            "bound_rule_reproduced_for_every_closure": all_ok("bound_rule_reproduced"),
            "no_record_from_the_casualty_attempt": all_ok("no_record_from_the_casualty_attempt"),
            "live_traversals": len(casualties),
        },
        "casualties": casualties,
        "checks": checks,
        "all_checks_pass": all_pass,
        "not_proven_here": [
            "the provider's own behaviour in the wild: what is read is the RUNNER's crash-site "
            "accounting of a real death, never a claim about the network",
            "the envelope arm on a LIVE death: provider_casualty is traceback-scoped by design and "
            "cannot be re-applied to a ledger string; its evidence remains the fixture battery in "
            "experiments/EXP-014/probes/casualty_014.json",
            "any statement about what the interrupted call itself would have cost: _CallLog is "
            "in-memory and died with the process, which is why the bound exists",
        ],
        "writes": [str(Path(a.json).relative_to(LAB)) if str(a.json).startswith(str(LAB))
                   else str(a.json)],
    }

    out = Path(a.json)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")

    print(f"LIVE CASUALTY PROBE ({len(casualties)} casualty closure(s), ledger {len(lines)} entries, "
          f"sha {sha[:12]})")
    for c in casualties:
        st = c["classifier"].get("provider_http_status")
        print(f"  {c['arm']} d{c['draw']} a{c['attempt']} {c['at']}  {c['exception']}"
              + (f"  [HTTP {st}: a provider refusal under the transport label]" if st else "")
              + f"  closed ${c['cost_usd']:.6f} (partial ${c['partial_usd']:.6f} + bound "
                f"${c['bound_usd']:.6f}) settled by {c['classifier']['settled_by'][0]}")
        print(f"      guard clear after closure: {c['open_pairs_after_closure']} ; next announcement "
              f"{c['next_announcement']['arm'] if c['next_announcement'] else None} "
              f"d{c['next_announcement']['draw'] if c['next_announcement'] else None} at "
              f"{c['next_announcement']['at'] if c['next_announcement'] else None} ; record "
              f"{c['record_origin']} ; counter {c['counter_status']!r}")
    for c in checks:
        print(f"  {'PASS' if c['ok'] else 'FAIL'}  {c['id']}  |  {c['detail']}")
    print(f"status {payload['status']} — cost $0.00, no key, no network, no store write")
    print(f"receipt: {out}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
