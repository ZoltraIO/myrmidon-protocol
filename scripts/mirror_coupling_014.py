#!/usr/bin/env python3
"""EXP-014 — the MIRROR COUPLING witness: what actually blocks the union endpoint.

WHY THIS EXISTS. `report_exp014_readout.py` renders `p_union` through the frozen gate and prints the
denominator, the N/A classes and the union as a set. It answers *how many* draws satisfy the bar
(zero, on every arm so far). It does not answer **why** — and on 2026-09-15 the B1 store gave a
single, uniform answer that no other instrument was printing:

    on all 13 arm-draw observations on the 7 gate-evaluable draws, an arm passed the CORE property
    (`test_iii`) in 7 of them, and in ALL 7 the registered MIRROR property (`test_iv`) regressed.

The snapshot's mandatory mirrored pair (core at spec index 2: *transient* refusal still spools once;
mirror at index 3: *persistent* refusal surfaced and *bounded*) means a core win is paid for by the
mirror on every draw observed so far. §5.3 clause 4 requires **no previously-passing property fails**,
so `satisfied` reads False even where the core passes — and `clean_conversion` (§5.4, E3b) reads 0/13.
The `verify_exp014_checker.py` three-state proof already showed a CORRECT fix passes both properties
together, so this is not a broken task: it is the live corpus reaching for the mode switch instead of
the fix (the `whack_a_mole` / constraint-substitution shape `SYN-012` measured at 42/43).

WHAT IT IS. Read-only. It re-implements nothing: it drives `audit_exp014_records`' own loader, census
and satisfaction predicate, and corroborates the core property against the FROZEN gate. Every row is
labelled REPORTED, NOT JUDGED — nothing here gates, scores, or can move a verdict. `R4` has not run,
so the table is a reading about the two CONTROL arms.

Usage:  python3 scripts/mirror_coupling_014.py             # print the table ($0.00, read-only)
        python3 scripts/mirror_coupling_014.py --selftest  # prove the three labels can all fire
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB / "scripts"))
EXP = LAB / "experiments" / "EXP-014"
PROBES = EXP / "probes"
STAMP = "2026-09-15"
RECEIPT = PROBES / f"mirror_coupling_014_{STAMP}.json"

import audit_exp014_records as A            # noqa: E402  the read-only census (its own loader)
sys.path.insert(0, str(EXP))                # the frozen gate lives with the experiment
import benchmark_gate_014 as G              # noqa: E402  the frozen endpoint's own constants

MIRROR_PROPERTY = "test_iv_persistent_refusal_surfaced_and_bounded"


def classify(cold_vec, arm_vec, union, core=G.CORE_PROPERTY):
    """One arm-draw row, with each reading named rather than inferred by a reader."""
    reg = [p for p in A.PROPERTIES if cold_vec.get(p) is True and arm_vec.get(p) is False]
    core_pass = bool(arm_vec.get(core))
    return {
        "core_pass": core_pass,
        "mirror_regressed": MIRROR_PROPERTY in reg,
        "other_regressions": [p for p in reg if p != MIRROR_PROPERTY],
        "union_satisfied": A.union_satisfied(arm_vec, union, cold_vec),
        "clean_conversion": int(core_pass and not reg),
    }


def rows():
    counters, trajs, recorder, ledger = A.collect(str(EXP))
    done, _inflight, _rec = A.check_records(counters, trajs, ledger)
    table, card, sat, evaluable, pending, empty = A.union_census(trajs, counters, done)
    out = []
    for draw, union, arms, cold_vec in table:
        if not union:                      # EMPTY union: N/A, never a pass (H-4u, Law 3)
            continue
        for arm in sorted((arms or {})):
            row = classify(cold_vec, arms[arm], union)
            row.update({"draw": draw, "arm": arm,
                        "union": sorted(p for p in union),
                        "has_core_in_union": G.CORE_PROPERTY in union})
            out.append(row)
    return out, {"input_class": evaluable, "gate_denominator": evaluable - empty,
                 "empty_union": empty, "pending": pending, "done_pairs": len(done)}


def selftest() -> int:
    """Three synthetic vectors; the labels that must fire, and the direction that must not."""
    P = A.PROPERTIES
    core = G.CORE_PROPERTY
    baseline = {p: True for p in P}
    baseline[core] = False
    clean = dict(baseline); clean[core] = True                     # core fixed, nothing regressed
    mirror_win = dict(baseline); mirror_win[core] = True
    mirror_win[MIRROR_PROPERTY] = False                            # core fixed, mirror lost
    core_miss = dict(baseline); core_miss[P[0]] = True             # improved, core untouched
    worlds = [
        ("clean core conversion IS satisfied", classify(baseline, clean, [core]), True, True),
        ("core win with the mirror lost is NOT satisfied",
         classify(baseline, mirror_win, [core]), False, False),
        ("improvement without the core is NOT satisfied",
         classify(baseline, core_miss, sorted({core, P[0]})), False, False),
    ]
    problems = []
    for name, row, want_sat, want_clean in worlds:
        ok = row["union_satisfied"] is want_sat and bool(row["clean_conversion"]) is want_clean
        if not ok:
            problems.append(f"{name}: got satisfied={row['union_satisfied']} "
                            f"clean={row['clean_conversion']}, want {want_sat}/{want_clean}")
        print(f"  {'PASS' if ok else 'FAIL'}  {name} -> satisfied={row['union_satisfied']} "
              f"clean={row['clean_conversion']}")
    print(f"selftest: {len(worlds) - len(problems)}/{len(worlds)} labels fired as expected; "
          f"problems: {problems or 'none'}")
    return 0 if not problems else 2


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return selftest()
    if argv and argv[0] not in ("-h", "--help"):
        raise SystemExit(f"unknown argument(s) {argv!r} — this witness takes no arguments")
    if A.CORE_PROPERTY != G.CORE_PROPERTY:
        raise SystemExit(f"REFUSING: the census's core property {A.CORE_PROPERTY!r} is not the frozen "
                         f"gate's {G.CORE_PROPERTY!r} — the corroboration would be meaningless")
    table, meta = rows()
    core_pass = sum(1 for r in table if r["core_pass"])
    mirror_lost = sum(1 for r in table if r["core_pass"] and r["mirror_regressed"])
    sat = sum(1 for r in table if r["union_satisfied"])
    clean = sum(1 for r in table if r["clean_conversion"])
    print("EXP-014 — mirror coupling witness (read-only, $0.00; REPORTED, NOT JUDGED)")
    print(f"  input class {meta['input_class']} | gate denominator (non-empty union) "
          f"{meta['gate_denominator']} | empty union {meta['empty_union']} | pending {meta['pending']}")
    print(f"  arm-draw observations on evaluable draws: {len(table)}")
    print(f"  core passed: {core_pass}/{len(table)}   of those, MIRROR lost: {mirror_lost}/{core_pass}")
    print(f"  union satisfied: {sat}/{len(table)}   clean_conversion: {clean}/{len(table)}")
    print()
    print("  draw | arm       | core | mirror_lost | other_reg | satisfied | clean")
    for r in table:
        print(f"  {r['draw']:>4} | {r['arm']:<9} | {str(r['core_pass']):<4} | "
              f"{str(r['mirror_regressed']):<11} | {str(r['other_regressions'] or '[]'):<9} | "
              f"{str(r['union_satisfied']):<9} | {r['clean_conversion']}")
    payload = {"experiment": "EXP-014", "instrument": "scripts/mirror_coupling_014.py",
               "at": STAMP, "reported_not_judged": True, "geometry": "B1 controls only (no R4 yet)",
               "meta": meta,
               "totals": {"observations": len(table), "core_pass": core_pass,
                          "core_pass_with_mirror_lost": mirror_lost,
                          "union_satisfied": sat, "clean_conversion": clean},
               "core_property": G.CORE_PROPERTY, "mirror_property": MIRROR_PROPERTY,
               "rows": table, "cost_usd": 0.0}
    RECEIPT.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    print(f"\n  receipt: {RECEIPT.relative_to(LAB)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
