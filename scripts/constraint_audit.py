#!/usr/bin/env python3
"""constraint_audit.py — target conversion vs CLEAN conversion vs Pareto vs integration.

Echo review (2026-09-12, part 2, items 1 and 5) turned a methodological wish into a hard
requirement after EXP-012 draw 11:

    A conversion should only count as clean if the target property changes FAIL->PASS
    without any previously passing coupled property changing PASS->FAIL. Otherwise
    Myrmidon can statistically "learn from reasons" by playing whack-a-mole with
    constraints.

and, one level up:

    Do not confuse search diversity, environmental memory, and CONSTRAINT INTEGRATION.
    Integration is the one Myrmidon has not demonstrated: worker A finds constraint X,
    worker B finds constraint Y, and the colony produces X intersection Y. A colony that
    satisfies X by violating Y has substituted a constraint, not integrated one.

This auditor reads the arm trajectories and RE-DERIVES every verdict's property vector
with the same replay instrument the gate's H-4e clause uses (`scripts/diag_exp012.py`),
so the labels rest on reality rather than on a record's own paperwork. It writes nothing
into the experiment: it is a read-only companion that must accompany the verdict.

Labels, per (draw, arm), against that draw's OWN cold baseline (A_cold):

  improved            baseline FAIL -> arm PASS
  regressed           baseline PASS -> arm FAIL          (the trade Echo is worried about)
  target_conversion   the core property (test_iii) goes FAIL -> PASS
  clean_conversion    target_conversion AND no regression
  whack_a_mole        target_conversion AND a regression   (draw 11's shape, named)
  pareto_improvement  improved non-empty AND regressed empty
  constraint_integration (self)
                      regressed empty AND every property the baseline failed now passes
                      -- the arm satisfies the whole constraint set, not a subset
  integration_union   the UNION over the draw's arms of constraints each arm solved
                      (improved sets across A_R1 / C_single_R1 / C_react_R1) is satisfied
                      by this arm with no regression -- this is the X intersection Y bar

REPAIRED 2026-09-13 (instrument only: no threshold, no gate math, no verdict touched) after the
EXP-012 verdict read this instrument's own headline. Three labels can be VACUOUS, and a vacuous
True is a fabricated reading:

  * `integration_union` on an EMPTY union. `all()` over the empty set is True, but on a draw where
    no arm improved anything there is no union to satisfy -- the bar is **N/A**, not a pass.
    EXP-012: 11 of 15 draws. (This is why the first headline said `union-integration 19`.)
  * `constraint_integration` when the baseline failed NOTHING: there is no failed property to
    integrate, so there is nothing for the label to be about.
  * every improvement-shaped label when the cold baseline is NOT COMPARABLE -- a baseline that
    died at COLLECTION carries an all-false vector that never reached the property level, so
    "the arm improved on it" is not attributable to the arm. EXP-012: 1 draw (2). The raw
    improved/regressed sets are still recorded; the labels are None with a reason.

A metric is now reported as `value / evaluable` with the N/A rows counted and named, so no
headline can be quoted without its denominator. `headline` is written into the JSON too.

HOST GATE: replays run the frozen checker, so this script refuses to run while the host
is starved (the same rule the EXP-012 driver uses: load1 > max(6 * ncpu, 48)). A paid
draw in flight must not be starved by the lab's own auditing. Override with --force and
say why.

CLI:
  python3 scripts/constraint_audit.py --draws 11          # minimal, targeted
  python3 scripts/constraint_audit.py --all               # whole corpus (verdict time)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB / "scripts"))
EXP = LAB / "experiments" / "EXP-012"
TRAJ = EXP / "trajectories"
OUT = LAB / "research" / "traces" / "constraint_integration.json"

CORE_FALLBACK = "test_iii_transient_failure_still_commits_once"
ARMS = ("A_R1", "C_single_R1", "C_react_R1")
COLD = "A_cold"
NAME = re.compile(r"^draw(\d+)-(A_cold|A_R1|C_single_R1|C_react_R1)-")


def core_property() -> tuple[str, str]:
    """The core property is whatever the FROZEN GATE says it is — never a name this
    auditor remembers.

    Why this function exists: the first run of this script hard-coded EXP-011's name
    (`..._still_credits_once`) and therefore reported draw 11's colony conversion as
    `target_conversion: false`, contradicting the gate. EXP-012's attempt-2 snapshot
    names the same property `..._still_commits_once` (credit -> commit). Reading the
    constant out of the gate source removes the whole class of error: a rename can no
    longer make this instrument quietly disagree with the thing it is auditing.
    Parsed, not imported, so the gate is never executed as a side effect."""
    src = (EXP / "benchmark_gate_012.py").read_text()
    m = re.search(r'^CONV_PROPERTY\s*=\s*["\']([^"\']+)["\']', src, re.M)
    if not m:
        return CORE_FALLBACK, "fallback (no CONV_PROPERTY found in the gate; this is a finding)"
    return m.group(1), "frozen gate (benchmark_gate_012.py CONV_PROPERTY)"


def host_load_ok() -> tuple[bool, str, float]:
    ncpu = os.cpu_count() or 8
    limit = max(6 * ncpu, 48)
    load1 = os.getloadavg()[0]
    return load1 <= limit, f"load1={load1:.1f} limit={limit}", load1


def replays_for(draws: set[int] | None) -> list[tuple[int, str, Path]]:
    out = []
    for p in sorted(TRAJ.glob("draw*-*.json")):
        m = NAME.match(p.name)
        if not m:
            continue
        d, arm = int(m.group(1)), m.group(2)
        if draws and d not in draws:
            continue
        if arm == COLD or arm in ARMS:
            out.append((d, arm, p))
    return out


DERIVED = ("target_conversion", "clean_conversion", "whack_a_mole", "pareto_improvement",
           "net_regression", "constraint_integration", "integration_union")

# N/A reasons, kept as constants so the summary can count them without re-deriving prose.
EMPTY_UNION = ("empty union: no arm improved anything on this draw, so there is no union of "
               "constraints to satisfy")
NONCOMPARABLE = ("the cold baseline failed at COLLECTION (or crashed): its all-false vector never "
                 "reached the property level, so no improvement on it is attributable to the arm")


def label(baseline: dict, arm: dict, union_improved: set[str], core: str,
          comparable: bool = True) -> dict:
    """Labels for one (arm, draw) against that draw's OWN cold baseline.

    A label is None (N/A) -- never True -- when it would be vacuously true: an empty union,
    a baseline with nothing left to integrate, or a baseline that is not comparable at all.
    See the module docstring's REPAIRED note; the reasons land in `na` so the JSON explains
    itself instead of asking a reader to reconstruct the logic."""
    imp = {k for k in baseline if not baseline[k] and arm.get(k)}
    reg = {k for k in baseline if baseline[k] and not arm.get(k)}
    target = bool(arm.get(core)) and not baseline.get(core, False)
    baseline_failed = [k for k in baseline if not baseline[k]]
    row = {
        "improved": sorted(imp), "regressed": sorted(reg),
        "target_conversion": target,
        "clean_conversion": target and not reg,
        "whack_a_mole": target and bool(reg),
        "pareto_improvement": bool(imp) and not reg,
        # A pure regression: a property was sacrificed and NOTHING was gained. Under a
        # conversion-only metric this is invisible -- it scores the same as no change.
        # Found on EXP-012 draw 7, where the single-pass colony dropped test_iv without
        # gaining test_iii.
        "net_regression": bool(reg) and not imp,
        "constraint_integration": (not reg) and all(arm.get(k) for k in baseline_failed),
        "integration_union": (not reg) and all(arm.get(k) for k in union_improved),
        "comparable_baseline": comparable,
        "na": {},
    }
    if not comparable:
        for k in DERIVED:
            row[k] = None
            row["na"][k] = NONCOMPARABLE
        return row
    if not baseline_failed:
        row["constraint_integration"] = None
        row["na"]["constraint_integration"] = "the baseline failed nothing: nothing to integrate"
    if not union_improved:
        row["integration_union"] = None
        row["na"]["integration_union"] = EMPTY_UNION
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", default="")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    draws = None if a.all else {int(x) for x in a.draws.split(",") if x.strip()}

    ok, note, _ = host_load_ok()
    print(f"host gate: {note} -> {'OK' if ok else 'STARVED'}")
    if not ok and not a.force:
        print("refusing: a paid run may be in flight and these replays run the frozen "
              "checker. Re-run when the load drops (the driver uses the same rule), or "
              "pass --force and record why.")
        return 3

    import diag_exp012 as D  # the gate's own replay instrument (H-4e)

    core, core_src = core_property()
    print(f"core property: {core}  [source: {core_src}]")
    tasks_root = EXP / "tasks"
    targets = replays_for(draws)
    print(f"replaying {len(targets)} trajectories from EXP-012 "
          f"({'all draws' if draws is None else 'draws ' + a.draws})\n")
    vec: dict[tuple[int, str], dict] = {}
    meta: dict[tuple[int, str], dict] = {}
    for d, arm, p in targets:
        try:
            r = D.replay_file(p, tasks_root)
        except Exception as e:
            print(f"  draw{d} {arm}: replay failed ({type(e).__name__}: {e}) — skipped")
            continue
        v = r.get("vector") or {}
        vec[(d, arm)] = v
        meta[(d, arm)] = {"exit": r.get("replayed_exit"), "token": r.get("replayed_token"),
                          "failure_mode": r.get("failure_mode"), "file": p.name}
        print(f"  draw{d} {arm}: {r.get('replayed_token')} mode={r.get('failure_mode')} "
              f"vector={''.join('1' if v.get(k) else '0' for k in sorted(v))}")

    missing = [f"draw{d} {a}" for (d, a), v in vec.items() if core not in v]
    if missing:
        print(f"\nFATAL: the core property {core!r} is absent from these vectors: "
              f"{missing}. The gate's own endpoint cannot be evaluated on them, so this "
              f"auditor refuses to label anything (a silent default here would be a "
              f"fabricated reading).")
        return 4

    rows = []
    noncomparable: list[dict] = []
    for d in sorted({k[0] for k in vec}):
        base = vec.get((d, COLD))
        if base is None:
            print(f"\ndraw {d}: no cold baseline vector — arms skipped")
            continue
        bmeta = meta.get((d, COLD), {})
        # Comparable iff the cold baseline reached the property level: either it passed (exit 0,
        # no failure mode) or it failed a PROPERTY. A baseline that died at COLLECTION carries an
        # all-false vector that is not a property vector, so no arm improvement on it is
        # attributable to the arm. EXP-012 draw 2 is the case that produced this repair: its cold
        # source died at COLLECTION and three of the corpus's four "Pareto improvements" were
        # comparisons against it.
        comparable = bmeta.get("exit") == 0 or bmeta.get("failure_mode") == "PROPERTY"
        if not comparable:
            noncomparable.append({"draw": d, "exit": bmeta.get("exit"),
                                  "failure_mode": bmeta.get("failure_mode"),
                                  "file": bmeta.get("file")})
            print(f"\ndraw {d}: cold baseline NOT COMPARABLE "
                  f"(exit={bmeta.get('exit')} mode={bmeta.get('failure_mode')}) — its arms' "
                  f"derived labels are N/A; raw improved/regressed sets are still recorded")
        arms = {a_: vec[(d, a_)] for a_ in ARMS if (d, a_) in vec}
        union: set[str] = set()
        for a_, v in arms.items():
            union |= {k for k in base if not base[k] and v.get(k)}
        if union:
            print(f"draw {d}: union of arm-improved constraints = "
                  f"{sorted(k.split('_')[1] for k in union)}")
        for a_, v in arms.items():
            lab = label(base, v, union, core, comparable)
            rows.append({"draw": d, "arm": a_, **lab, "meta": meta[(d, a_)]})

    if not rows:
        print("\nno complete draw (cold baseline + at least one arm) in scope")
        return 1

    def tally(key: str) -> tuple[int, int]:
        return (sum(1 for r in rows if r[key] is True),
                sum(1 for r in rows if r[key] is not None))

    counts = {k: tally(k)[0] for k in DERIVED}
    evaluable = {k: tally(k)[1] for k in DERIVED}
    ndraws = len({r["draw"] for r in rows})
    u_draws = sorted({r["draw"] for r in rows if r["integration_union"] is not None})
    u_sat = sorted({r["draw"] for r in rows if r["integration_union"] is True})
    u_empty = sorted({r["draw"] for r in rows if r["na"].get("integration_union") == EMPTY_UNION})
    nc_draws = sorted({c["draw"] for c in noncomparable})
    headline = {
        "n_rows": len(rows), "n_draws": ndraws,
        "counts": counts, "evaluable": evaluable,
        "na_rows": {k: len(rows) - evaluable[k] for k in DERIVED},
        "union_evaluable_draws": u_draws, "union_satisfied_draws": u_sat,
        "union_empty_draws": u_empty, "non_comparable_draws": noncomparable,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"core_property": core, "core_source": core_src,
                               "rows": rows, "headline": headline}, indent=1))

    def cell(r: dict, k: str) -> str:
        return "n/a" if r[k] is None else str(r[k])

    print(f"\n{'draw':>4} {'arm':12} {'target':>6} {'clean':>5} {'pareto':>6} "
          f"{'integ':>5} {'union':>5}  regressed")
    for r in rows:
        print(f"{r['draw']:>4} {r['arm']:12} {cell(r, 'target_conversion'):>6} "
              f"{cell(r, 'clean_conversion'):>5} {cell(r, 'pareto_improvement'):>6} "
              f"{cell(r, 'constraint_integration'):>5} {cell(r, 'integration_union'):>5}  "
              f"{','.join(p.split('_')[1] for p in r['regressed']) or '-'}")

    print("\n--- headline (every metric over the rows where it is MEASURABLE; vacuous is N/A, "
          "not a pass) ---")
    print(f"{'metric':24} {'value':>7} {'evaluable':>10} {'N/A':>6}")
    for k in DERIVED:
        print(f"{k:24} {counts[k]:>7} {evaluable[k]:>10} {headline['na_rows'][k]:>6}")
    print(f"\ntarget conversions {counts['target_conversion']}/{evaluable['target_conversion']} | "
          f"clean {counts['clean_conversion']} | whack-a-mole {counts['whack_a_mole']} | "
          f"pareto {counts['pareto_improvement']}/{evaluable['pareto_improvement']} | "
          f"integration {counts['constraint_integration']}/{evaluable['constraint_integration']} | "
          f"union-integration {counts['integration_union']}/{evaluable['integration_union']} | "
          f"net regressions {counts['net_regression']}")
    print(f"union bar: EVALUABLE (non-empty union) on {len(u_draws)}/{ndraws} draws — satisfied on "
          f"{len(u_sat)} of those {u_sat}; N/A on {len(u_empty)} draws with an empty union {u_empty}"
          f" and on {len(nc_draws)} non-comparable baseline draw(s) {nc_draws}")
    if noncomparable:
        print("non-comparable cold baselines (all derived labels N/A, raw sets kept): "
              + "; ".join(f"draw{c['draw']} (exit={c['exit']} mode={c['failure_mode']})"
                          for c in noncomparable))
    if counts["target_conversion"] and counts["clean_conversion"] < counts["target_conversion"]:
        print(f"READING: {counts['target_conversion'] - counts['clean_conversion']} of "
              f"{counts['target_conversion']} conversions moved the solution across a "
              f"constraint boundary instead of repairing the constraint. By this metric "
              f"Myrmidon has demonstrated constraint SUBSTITUTION, not integration.")
    print(f"\nwritten: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
