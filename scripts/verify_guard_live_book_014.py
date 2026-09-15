#!/usr/bin/env python3
"""EXP-014 — the STAGED driver guard, evaluated against the LIVE book. $0.00, read-only.

WHY THIS EXISTS

`scripts/rehearse_driver_abort_014.py` (tick 12) staged an 8-line guard plus a 33-line helper and
drove them through 25 worlds. Every one of those worlds INJECTED ITS OWN BOOK — the helper is called
there as `settled_casualty_state(arm, draw, book)`. Two things were therefore never exercised, and
that file names both rather than papering over them:

  1. the helper's **default path**, `X.spend_ledger()` — *the call the live driver will actually
     make*. A rehearsal that always injects its subject's input cannot see a subject whose default
     input is wrong (the `all([])` defect in its most ordinary coat).
  2. the guard's verdict on **the real events this phase has produced**. The live book now carries a
     SECOND provider transport death (`R4` draw 13, 22:39:46Z, settled at the crash site for
     $0.035180), and the driver that counts it is still the OLD policy. The staged repair should be
     checked against the events it was written for, not only against worlds built for it.

WHAT IT DOES

Reads the live ledger with the runner's OWN `spend_ledger()` (the default path), derives the
EXPECTATION for every announced identity from that same book, and calls the guard's default path on
each. The expectation is derived, never typed:

  * a closure carrying `casualty: True`                  -> the guard must say **True** (a priced
                                                            provider death, not a broken lab);
  * a closure WITHOUT the flag                           -> **False** (a record or a refusal);
  * a pair closed by a hand `reconciled` line             -> **False** (reconciliation happens
                                                            between drives, not at a crash site);
  * an announced pair with no closure                     -> **False**, and the reason must name the
                                                            pair as still OPEN;
  * a draw with no announcement at all                    -> **False**.

Two readings it reports rather than smooths: (a) it is a **two-implementation cross-check on one
book**, not an independent oracle — both reader and expectation read the same lines, and the value
is that the guard is a different implementation of the same rule; (b) the ledger can **grow during
the evaluation** (a draw is in flight right now), so the book is hashed before and after and a move
is recorded as metadata with the evaluation repeated once, rather than silently mixed.

WHAT IT DOES NOT DO: no lane key, no network, no live call, no ledger write, no counter or trajectory
write, no recorder-store write, no edit to the driver, and no claim that the patch is landed — it
ASSERTS the live driver does not contain the helper (the patch is staged for the B2 boundary, and
`LAB_RULES` §9 forbids an instrument edit under a live phase). It writes one receipt of its own.

Exit 0 = every identity agrees with its derived expectation; 1 = a disagreement (a finding).

Usage:  python3 scripts/verify_guard_live_book_014.py [--json OTHER_PATH]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
SCRIPTS = LAB / "scripts"
EXP = LAB / "experiments" / "EXP-014"
PROBES = EXP / "probes"
DRIVER = SCRIPTS / "drive_exp014.py"
LEDGER = EXP / "spend_ledger.jsonl"
DEFAULT_RECEIPT = PROBES / "guard_live_book_014.json"

sys.path.insert(0, str(SCRIPTS))

import run_exp014 as X                                   # noqa: E402  the live runner (read-only)
from rehearse_driver_abort_014 import GUARD_HELPER_SRC   # noqa: E402  the STAGED source, never retyped

ANN = ("attempt_started", "recorder_started")
CLO = ("attempt_finished", "recorder_finished")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def make_guard(book=None):
    """The STAGED helper, exec'd from ITS own source text (imported, never retyped).

    `book=None` is the DEFAULT path -- `X.spend_ledger()` inside the helper -- which is what the live
    driver calls. Nothing here ever passes a book on the default path, so the two paths cannot be
    confused in this file's own output.
    """
    ns: dict = {"X": X}
    exec(compile(GUARD_HELPER_SRC, "<staged-guard-helper>", "exec"), ns)   # noqa: S102
    fn = ns["settled_casualty_state"]
    if book is None:
        return fn, "default path (X.spend_ledger())"
    return (lambda arm, draw: fn(arm, draw, book)), "injected book"


def identities(lines: list) -> list[tuple[str, int]]:
    """Every (arm, draw) the live book has ever ANNOUNCED -- derived from the book, order preserved."""
    out: list[tuple[str, int]] = []
    for e in lines:
        if e.get("event") in ANN:
            k = (e.get("arm"), int(e.get("draw") or 0))
            if k not in out:
                out.append(k)
    return out


def derive(arm: str, draw: int, lines: list) -> tuple[bool, str, str]:
    """`(expected, why, pole)` for one identity, computed from the book -- never hand-typed."""
    ann = None
    for e in lines:
        if (e.get("arm") == arm and int(e.get("draw") or 0) == int(draw)
                and e.get("event") in ANN):
            ann = e
    if ann is None:
        return False, "no announcement in the book at all", "unannounced"
    key = X.ledger_key(ann)
    for e in lines:
        if e.get("event") in CLO and X.ledger_key(e) == key:
            if e.get("casualty") is True:
                exc = str(e.get("exception") or "")
                pole = "settled_casualty_timeout" if "imeout" in exc else "settled_casualty"
                return True, (f"closed at the crash site with casualty=True "
                              f"({exc or 'no exception string'} for ${float(e.get('cost_usd') or 0.0):.6f})"), pole
            return False, "the pair closed WITHOUT the casualty flag (a record or a refusal)", "record_closed"
    for e in lines:
        if e.get("event") == "reconciled":
            for r in (e.get("resolves") or []):
                if len(r) >= 3 and tuple(r[:3]) == key[:3]:
                    return False, "closed BY HAND (a `reconciled` line)", "hand_reconciled"
    return False, "the announced pair is still OPEN", "open"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="evaluate the STAGED driver guard on the live book")
    ap.add_argument("--json", default=str(DEFAULT_RECEIPT))
    a = ap.parse_args(argv)

    checks: list[dict] = []

    def check(cid: str, ok: bool, detail: str) -> bool:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})
        return bool(ok)

    # ---- the write-watch: this script must write NOTHING while it evaluates --------------------
    writes: list[str] = []
    real_write_text = Path.write_text

    def watched(self, *aa, **kw):
        writes.append(str(self))
        return real_write_text(self, *aa, **kw)

    Path.write_text = watched
    try:
        # ---------------------------------------------------------------- the DEFAULT path (1)
        sha0 = sha256_file(LEDGER)
        lines = X.spend_ledger()
        guard, how = make_guard()                      # DEFAULT path: ledger=None inside the helper
        check("default_path_returns_a_list_of_dicts",
              isinstance(lines, list) and bool(lines) and all(isinstance(e, dict) for e in lines),
              f"X.spend_ledger() returned {type(lines).__name__} of {len(lines)} entr(ies); the "
              f"helper's default path is exercised ({how}) -- the call the live driver makes")
        check("default_path_matches_the_ledger_file",
              len(lines) == len([t for t in LEDGER.read_text().splitlines() if t.strip()]),
              f"the default path read {len(lines)} line(s), the ledger file holds "
              f"{len([t for t in LEDGER.read_text().splitlines() if t.strip()])} non-empty line(s)")

        # ---------------------------------------------------------------- evaluate every identity
        ids = identities(lines)
        rows = []
        for arm, draw in ids:
            exp, why, pole = derive(arm, draw, lines)
            got, got_why = guard(arm, draw)
            rows.append({"arm": arm, "draw": draw, "pole": pole, "expected": exp, "why": why,
                         "guard": bool(got), "guard_reason": got_why, "agree": bool(got) == exp})

        sha1 = sha256_file(LEDGER)
        moved = sha1 != sha0
        if moved:                                      # a draw closed mid-read: repeat once, record it
            lines = X.spend_ledger()
            guard, how = make_guard()
            ids = identities(lines)
            rows = []
            for arm, draw in ids:
                exp, why, pole = derive(arm, draw, lines)
                got, got_why = guard(arm, draw)
                rows.append({"arm": arm, "draw": draw, "pole": pole, "expected": exp, "why": why,
                             "guard": bool(got), "guard_reason": got_why, "agree": bool(got) == exp})
            sha1 = sha256_file(LEDGER)

        bad = [r for r in rows if not r["agree"]]
        by_pole: dict[str, int] = {}
        for r in rows:
            by_pole[r["pole"]] = by_pole.get(r["pole"], 0) + 1
        settled = [r for r in rows if r["pole"].startswith("settled_casualty")]
        timeouts = [r for r in rows if r["pole"] == "settled_casualty_timeout"]

        check("every_settled_casualty_is_recognised",
              bool(settled) and all(r["guard"] for r in settled),
              f"{len(settled)} identity(ies) closed at the crash site with casualty=True -> the guard "
              f"excuses all of them: "
              + ", ".join(f"{r['arm']} d{r['draw']}" for r in settled))
        check("every_live_timeout_traversal_is_recognised",
              bool(timeouts) and all(r["guard"] for r in timeouts),
              f"{len(timeouts)} of them carry the timeout class ("
              + ", ".join(f"{r['arm']} d{r['draw']}" for r in timeouts)
              + ") -- the same class as the live death this phase produced")
        check("every_record_closed_pair_is_not_excused",
              all(not r["guard"] for r in rows if r["pole"] == "record_closed"),
              f"{by_pole.get('record_closed', 0)} pair(s) closed by a RECORD (no casualty flag) -> the "
              f"guard counts every one of them as a failure, as before")
        check("every_open_pair_is_not_excused",
              all(not r["guard"] and "OPEN" in r["guard_reason"]
                  for r in rows if r["pole"] == "open"),
              f"{by_pole.get('open', 0)} announced-but-unclosed pair(s) (the draw in flight) -> the "
              f"guard refuses to excuse any, and says why: "
              + "; ".join(f"{r['arm']} d{r['draw']}: {r['guard_reason']}"
                          for r in rows if r["pole"] == "open"))
        unann = [r for r in rows if r["pole"] == "unannounced"]
        check("any_unannounced_draw_is_not_excused",
              all(not r["guard"] for r in unann),
              f"{len(unann)} unannounced identity(ies) reached the guard (all False)"
              if unann else "no unannounced identity was offered to the guard in this reading (the "
                            "book has announced every draw it lists) -- reported, not silently passed")
        hand = [r for r in rows if r["pole"] == "hand_reconciled"]
        check("any_hand_reconciled_pair_is_not_excused",
              all(not r["guard"] for r in hand),
              f"{by_pole['hand_reconciled']} pair(s) closed by a hand `reconciled` line -> not excused: "
              + ", ".join(f"{r['arm']} d{r['draw']}" for r in hand)
              if hand else "N/A in this reading: no announced pair is currently closed by a hand "
                           "`reconciled` line (the two historic reconciliations are recorded as "
                           "closures) -- named rather than counted as a pass")
        check("the_guard_agrees_with_the_book_on_every_identity",
              not bad,
              f"{len(rows)} identity(ies) evaluated, {len(bad)} disagreement(s)"
              + ("" if not bad else ": " + json.dumps(bad[:6])))

        driver_sha = sha256_file(DRIVER)
        check("the_patch_is_staged_not_landed",
              "settled_casualty_state" not in DRIVER.read_text(),
              f"the live driver's source does not contain `settled_casualty_state` (sha {driver_sha[:12]}) "
              "-- the repair is STAGED for the B2 boundary, which is what this reading is for; the "
              "running driver still holds the OLD policy in memory and this script changes nothing")
        check("no_write_during_the_evaluation",
              writes == [],
              f"{len(writes)} write(s) during the evaluation window (want 0): the guard is a READER"
              if writes else "nothing was written while the guard was evaluated (the receipt is "
                             "written after the watch is removed)")
    finally:
        Path.write_text = real_write_text

    all_pass = all(c["ok"] for c in checks)
    payload = {
        "probe": "guard_live_book_014",
        "experiment": "EXP-014",
        "at": now_iso(),
        "status": "OK" if all_pass else "FINDING",
        "read_only": True,
        "spend_usd": 0.0,
        "network": False,
        "key_read": False,
        "live_calls": 0,
        "question": ("Would the STAGED driver guard (tick 12's abort-policy repair) treat this "
                     "phase's real no-records correctly, through the DEFAULT ledger path the live "
                     "driver actually calls?"),
        "guard_source": "scripts/rehearse_driver_abort_014.py::GUARD_HELPER_SRC (imported, not retyped)",
        "guard_default_path": make_guard()[1],
        "ledger": {"path": str(LEDGER.relative_to(LAB)), "entries": len(lines),
                   "sha256_before": sha0, "sha256_after": sha1,
                   "moved_during_evaluation": moved},
        "driver": {"path": str(DRIVER.relative_to(LAB)), "sha256": driver_sha,
                   "contains_staged_helper": False},
        "readings": {
            "identities_evaluated": len(rows),
            "by_pole": by_pole,
            "disagreements": bad,
            "settled_casualties_excused": [{"arm": r["arm"], "draw": r["draw"],
                                            "reason": r["guard_reason"]} for r in settled],
            "timeout_traversals_excused": [{"arm": r["arm"], "draw": r["draw"]} for r in timeouts],
            "open_pairs_refused": [{"arm": r["arm"], "draw": r["draw"],
                                    "reason": r["guard_reason"]} for r in rows if r["pole"] == "open"],
        },
        "rows": rows,
        "checks": checks,
        "all_checks_pass": all_pass,
        "not_proven_here": [
            "that the patch is LANDED: it is staged, and this reading asserts the live driver does "
            "not contain it (an instrument edit under a live phase is forbidden, LAB_RULES 9)",
            "an independent oracle: expectation and guard are two implementations reading the SAME "
            "book -- the value is that they are different implementations of the same rule",
            "anything about a future no-record: this is the guard's verdict on the events the book "
            "already holds, not a prediction of the next one",
        ],
    }

    out = Path(a.json)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")

    print(f"STAGED GUARD vs LIVE BOOK — {len(rows)} identity(ies), ledger {len(lines)} entries, "
          f"sha {sha1[:12]}{' (MOVED during evaluation)' if moved else ''}")
    for r in settled + [x for x in rows if x["pole"] in ("open", "unannounced")]:
        print(f"  {'excused' if r['guard'] else 'counted'}  {r['arm']} d{r['draw']} [{r['pole']}]  "
              f"{r['guard_reason']}")
    for c in checks:
        print(f"  {'PASS' if c['ok'] else 'FAIL'}  {c['id']}  |  {c['detail']}")
    print(f"status {payload['status']} — cost $0.00, no key, no network, no live call, no ledger write")
    print(f"receipt: {out}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
