#!/usr/bin/env python3
"""$0.00, read-only: does the spend ledger SEE a re-announced recorder?

The trap this instrument exists for (found live 2026-09-14, priced by hand at 07:47Z): a recorder
call that died on the provider's transport announced a pair no later code path could close, and
because every recorder announcement was HARD-WIRED to `attempt=1` it collided with the already-CLOSED
key of the FIRST attempt — so the guard saw a clean book while ~$0.0032 of real spend was invisible.

A differential that only ever compares the fixed path to itself proves nothing, so this runs the
PRE-FIX keying and the FIXED keying side by side over a COPY of the real ledger and prints both. The
first draft of this instrument claimed pole (3) discriminated between the two keyings; it did not,
and the instrument said so (exit 1) rather than being worded until it agreed — the honest reading is
that the fix is the ORDINAL (pole 2/3) and the ROLE is a second, separate hole (pole 4).

Poles, each measured, each with what it does and does NOT prove:
  1 back-compat   the untouched ledger reads the SAME open set under both keyings, so the three
                  hand-reconciliations (3-element `resolves`) keep closing what they closed
  2 the real hole appending the historical line EXACTLY as written (draw 14, attempt=1) leaves the
                  pair invisible to BOTH readers: this pole proves the key change alone is not the fix
  3 the live fix  appending it with the ordinal `run_recorder` announces now (attempt=2) makes the
                  pair VISIBLE; this pole does NOT discriminate the keyings (a distinct ordinal was
                  never the collision) — it proves the deployed fix closes the hole
  4 role disjoint same `(arm, draw, attempt)` triple, two roles: an arm `attempt_finished` must NOT
                  close an announced recorder pair. This is the pole that measures the ROLE half.

Exit 0 if every pole holds, 1 otherwise. No network, no lane key, no live call, no lab spend; the real
ledger is opened read-only and the copies live in a temp dir that is removed on exit.
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB / "scripts"))
import run_exp013 as X                                                     # noqa: E402

REAL = LAB / "experiments" / "EXP-013" / "spend_ledger.jsonl"
TREATMENT = X.TREATMENT


def old_key(e):
    """The PRE-2026-09-14 identity, restated rather than described, so the comparison measures."""
    return (e.get("arm"), e.get("draw"), int(e.get("attempt") or 1))


def old_open(rows):
    started, closed = {}, set()
    for e in rows:
        key = old_key(e)
        ev = e.get("event")
        if ev in ("attempt_started", "recorder_started"):
            started.setdefault(key, e)
        elif ev in ("attempt_finished", "recorder_finished"):
            closed.add(key)
        elif ev == "reconciled":
            for k in (e.get("resolves") or []):
                closed.add(tuple(k))
    return sorted(k for k in started if k not in closed)


def new_open(path):
    """The runner's own reader, pointed at a copy: (open pairs, recorded, reconciled)."""
    saved = X.SPEND_LEDGER
    X.SPEND_LEDGER = Path(path)
    try:
        recorded, reconciled, open_, _detail = X.ledger_totals()
        return open_, recorded, reconciled
    finally:
        X.SPEND_LEDGER = saved


def write(path, rows):
    Path(path).write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))


def main():
    problems = []
    base = [json.loads(l) for l in REAL.read_text().splitlines() if l.strip()]
    tmp = Path(tempfile.mkdtemp(prefix="exp013-ledger-key-"))
    try:
        print(f"real ledger: {len(base)} entries, {REAL.stat().st_size} bytes (read-only; copies in "
              f"a temp dir)")

        # ---- 1. back-compat ----------------------------------------------------------------
        write(tmp / "untouched.jsonl", base)
        n_open, rec, recn = new_open(tmp / "untouched.jsonl")
        o_open = old_open(base)
        print(f"\n(1) UNTOUCHED — old open={o_open or 'none'} | new open={n_open or 'none'} | "
              f"recorded ${rec:.6f} reconciled ${recn:.6f} effective ${rec + recn:.6f}")
        if o_open != n_open:
            problems.append(f"the key change moved the untouched ledger's open-pair set: "
                            f"{o_open} -> {n_open} (back-compat broken)")

        # ---- 2. the real hole, as it was written live --------------------------------------
        hist = {"event": "recorder_started", "arm": "recorder", "draw": 14, "attempt": 1}
        write(tmp / "historical.jsonl", base + [hist])
        n2, _r, _rn = new_open(tmp / "historical.jsonl")
        o2 = old_open(base + [hist])
        print(f"\n(2) THE REAL HOLE (draw 14's second recorder announcement at attempt=1, as written "
              f"live):")
        print(f"    pre-fix keying open={o2 or 'NONE — BLIND'} | fixed keying open={n2 or 'NONE'}")
        print("    -> both blind: the KEY alone is NOT the fix (the ORDINAL is)")
        if o2 or n2:
            problems.append("the historical collision pole did not reproduce as documented")

        # ---- 3. the deployed fix -----------------------------------------------------------
        post = {"event": "recorder_started", "arm": "recorder", "draw": 14, "attempt": 2}
        write(tmp / "postfix.jsonl", base + [post])
        n3, _r, _rn = new_open(tmp / "postfix.jsonl")
        print(f"\n(3) THE DEPLOYED FIX (same announcement, at the ordinal `run_recorder` passes now, "
              f"attempt=2):")
        print(f"    fixed keying open={n3 or 'NONE'}")
        print("    -> VISIBLE. (The pre-fix keying also sees it: this pole proves the deployed fix, "
              "not the keyings' difference.)")
        if not n3:
            problems.append("the fixed keying is STILL blind to a re-announced recorder")

        # ---- 4. the role half: same triple, two roles --------------------------------------
        rows = base + [
            {"event": "recorder_started", "arm": TREATMENT, "draw": 2, "attempt": 1},
            {"event": "attempt_started", "arm": TREATMENT, "draw": 2, "attempt": 1},
            {"event": "attempt_finished", "arm": TREATMENT, "draw": 2, "attempt": 1,
             "cost_usd": 0.01}]
        write(tmp / "roles.jsonl", rows)
        n4, _r, _rn = new_open(tmp / "roles.jsonl")
        o4 = old_open(rows)
        print(f"\n(4) ROLE DISJOINTNESS (a recorder pair and an arm attempt sharing the triple "
              f"({TREATMENT}, 2, 1), the arm one closed):")
        print(f"    pre-fix keying open={o4 or 'NONE — the arm closure MASKED the recorder pair'} | "
              f"fixed keying open={n4 or 'none'}")
        print("    -> the fixed reader keeps the recorder pair open: the role half measures")
        if o4:
            problems.append("the pre-fix keying did not mask the cross-role pair — the role pole "
                            "cannot discriminate and proves nothing")
        if not n4:
            problems.append("the fixed keying let an ARM closure close a RECORDER pair")

        # ---- 5. the live casualty shape, closed as the crash-site handler closes it ---------
        rows = base + [
            {"event": "recorder_started", "arm": "recorder", "draw": 14, "attempt": 2},
            {"event": "recorder_finished", "arm": "recorder", "draw": 14, "attempt": 2,
             "cost_usd": 0.00314, "casualty": True, "partial_usd": 0.0, "bound_usd": 0.00314,
             "exception": "fixture"}]
        write(tmp / "casualty.jsonl", rows)
        n5, rec5, recn5 = new_open(tmp / "casualty.jsonl")
        print(f"\n(5) CASUALTY-CLOSED — open={n5 or 'none'} | recorded ${rec5:.6f} "
              f"(+${rec5 - rec:.6f} over the untouched read) reconciled ${recn5:.6f}")
        if n5:
            problems.append("a casualty-closed pair still reads as open")
        if abs(rec5 - (rec + 0.00314)) > 1e-9:
            problems.append(f"the casualty closure did not land in `recorded` "
                            f"(${rec5:.6f} vs ${rec + 0.00314:.6f})")

        print("\nLEDGER KEY DIFFERENTIAL: " + ("OK — the deployed fix is visible, the untouched "
              "ledger is unmoved, the role key is disjoint and the casualty closure counts"
              if not problems else "PROBLEMS"))
        for p in problems:
            print(f"  ! {p}")
        return 0 if not problems else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
