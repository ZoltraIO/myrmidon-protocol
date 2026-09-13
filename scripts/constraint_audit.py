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


def label(baseline: dict, arm: dict, union_improved: set[str], core: str) -> dict:
    imp = {k for k in baseline if not baseline[k] and arm.get(k)}
    reg = {k for k in baseline if baseline[k] and not arm.get(k)}
    target = bool(arm.get(core)) and not baseline.get(core, False)
    return {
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
        "constraint_integration": (not reg) and all(arm.get(k) for k in baseline if not baseline[k]),
        "integration_union": (not reg) and all(arm.get(k) for k in union_improved),
    }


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
    for d in sorted({k[0] for k in vec}):
        base = vec.get((d, COLD))
        if base is None:
            print(f"\ndraw {d}: no cold baseline vector — arms skipped")
            continue
        arms = {a_: vec[(d, a_)] for a_ in ARMS if (d, a_) in vec}
        union: set[str] = set()
        for a_, v in arms.items():
            union |= {k for k in base if not base[k] and v.get(k)}
        for a_, v in arms.items():
            lab = label(base, v, union, core)
            rows.append({"draw": d, "arm": a_, **lab, "meta": meta[(d, a_)]})

    if not rows:
        print("\nno complete draw (cold baseline + at least one arm) in scope")
        return 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"core_property": core, "core_source": core_src,
                                "rows": rows}, indent=1))

    print(f"\n{'draw':>4} {'arm':12} {'target':>6} {'clean':>5} {'pareto':>6} "
          f"{'integ':>5} {'union':>5}  regressed")
    for r in rows:
        print(f"{r['draw']:>4} {r['arm']:12} {str(r['target_conversion']):>6} "
              f"{str(r['clean_conversion']):>5} {str(r['pareto_improvement']):>6} "
              f"{str(r['constraint_integration']):>5} {str(r['integration_union']):>5}  "
              f"{','.join(p.split('_')[1] for p in r['regressed']) or '-'}")

    print("\n--- headline ---")
    tgt = sum(r["target_conversion"] for r in rows)
    clean = sum(r["clean_conversion"] for r in rows)
    wam = sum(r["whack_a_mole"] for r in rows)
    par = sum(r["pareto_improvement"] for r in rows)
    integ = sum(r["constraint_integration"] for r in rows)
    union = sum(r["integration_union"] for r in rows)
    nreg = sum(r["net_regression"] for r in rows)
    print(f"target conversions {tgt}/{len(rows)} | clean {clean} | "
          f"whack-a-mole {wam} | pareto {par} | integration {integ} | union-integration {union} "
          f"| net regressions {nreg}")
    if tgt and clean < tgt:
        print(f"READING: {tgt - clean} of {tgt} conversions moved the solution across a "
              f"constraint boundary instead of repairing the constraint. By this metric "
              f"Myrmidon has demonstrated constraint SUBSTITUTION, not integration.")
    print(f"\nwritten: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
