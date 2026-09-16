#!/usr/bin/env python3
"""EXP-014 companion readout — the METHOD-003 label table over the scored corpus (READ-ONLY, $0.00).

WHY THIS EXISTS. The frozen gate prints `target_conversion` and (as `E3b`) `clean_conversion`, and
its union endpoint; it does not print the full METHOD-003 label set per arm. This instrument reads the
SAME `results.json` the gate scored, uses the gate's OWN union definition (`benchmark_gate_014.
union_endpoint`) and the lab's OWN label function (`constraint_audit.label`), and writes the table the
results document has to carry (brief section 5.6: `target_conversion`, `clean_conversion`,
`whack_a_mole`, `pareto_improvement`, `constraint_integration`, `net_regression`, the union as a set).

IT JUDGES NOTHING. It renders no verdict and reads no threshold. The gate is authoritative; this is a
labelled reading, and it is the reading that made the gate's own `clean_conversion` clause legible
(see the `gate_clean_vs_rederived` block: the gate's clause receives the cold RECORD rather than its
vector, so its `reg` set is always empty and its clean count degenerates to its target count —
disclosed in `results.md`, NOT repaired here: editing the frozen gate after results exist needs
sign-off, LAB_RULES section 9).

Usage:
  python3 scripts/readout_labels_014.py                  # print the table, write the receipt
  python3 scripts/readout_labels_014.py --quiet          # write the receipt only
"""

from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import constraint_audit as CA           # noqa: E402
import importlib.util as _ilu

EXP = os.path.join(LAB, "experiments", "EXP-014")
PROBE_OUT = os.path.join(EXP, "probes", "label_table_014.json")
LABELS = ("target_conversion", "clean_conversion", "whack_a_mole", "pareto_improvement",
          "net_regression", "constraint_integration", "integration_union")


def _gate_module():
    path = os.path.join(EXP, "benchmark_gate_014.py")
    spec = _ilu.spec_from_file_location("benchmark_gate_014_exp014", path)
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--results", default=os.path.join(EXP, "results.json"))
    ap.add_argument("--out", default=PROBE_OUT)
    args = ap.parse_args()

    gate = _gate_module()
    G = gate
    results = json.loads(open(args.results).read())
    props = gate.properties()
    core = G.CORE_PROPERTY
    draws = {tid: {int(k): v for k, v in t["draws"].items()} for tid, t in results["tasks"].items()}

    rows, per_arm = [], {arm: {lb: 0 for lb in LABELS} for arm in G.HOT_ARMS}
    regressed_props = {arm: {} for arm in G.HOT_ARMS}
    gate_clean_printed = {arm: 0 for arm in G.HOT_ARMS}
    true_clean = {arm: 0 for arm in G.HOT_ARMS}
    for tid in sorted(draws):
        for i in sorted(draws[tid]):
            draw = draws[tid][i]
            cold_rec = draw["cold"][G.COLD_ARM]
            cold_vec = cold_rec["recorded_vector"]
            ep = gate.union_endpoint(draw, props)
            union = set(ep["union"])
            comparable = bool(ep["comparable"])
            for arm in G.HOT_ARMS:
                rec = draw["hot"][arm]
                vec = rec["recorded_vector"]
                row = CA.label(cold_vec, vec, union, core, comparable=comparable)
                got = gate._derived_clean(rec, cold_rec)          # the gate's own printed basis
                gate_clean_printed[arm] += got
                reg_vs_vector = [p for p in vec if cold_vec.get(p) and not vec[p]]
                true_clean[arm] += int(row["target_conversion"] and not reg_vs_vector
                                       and rec["checker_state"] in ("PASS", "FAIL"))
                for lb in LABELS:
                    if row[lb] is True:
                        per_arm[arm][lb] += 1
                for p in reg_vs_vector:
                    regressed_props[arm][p] = regressed_props[arm].get(p, 0) + 1
                rows.append({
                    "draw": i, "arm": arm,
                    "cold_vector": cold_vec, "arm_vector": vec,
                    "union": sorted(p.split("::")[-1] for p in union),
                    "union_cardinality": len(union),
                    "union_satisfied": bool(row["integration_union"]),
                    "label": {lb: row[lb] for lb in LABELS},
                    "improved": [p.split("::")[-1] for p in row["improved"]],
                    "regressed": [p.split("::")[-1] for p in row["regressed"]],
                    "regressed_vs_cold_vector": [p.split("::")[-1] for p in reg_vs_vector],
                    "gate_clean_conversion": got,
                    "rederived_clean_conversion": int(
                        bool(row["target_conversion"]) and not reg_vs_vector
                        and rec["checker_state"] in ("PASS", "FAIL")),
                })

    n = max(len({r["draw"] for r in rows if r["arm"] == a}) for a in G.HOT_ARMS)
    evaluable = sum(1 for r in rows if r["arm"] == G.TREATMENT and r["union_cardinality"])
    out = {
        "instrument": "scripts/readout_labels_014.py",
        "purpose": "METHOD-003 label table over EXP-014's scored corpus (brief section 5.6), read-only",
        "at_utc": None,
        "cost_usd": 0.0, "live_calls": 0, "key_read": False, "network": False,
        "source": os.path.relpath(args.results, LAB),
        "n_draws": n,
        "union_evaluable": evaluable,
        "per_arm": per_arm,
        "regressed_property_frequency": regressed_props,
        "gate_clean_vs_rederived": {
            "note": "the gate's section 5.4 clause calls _derived_clean(rec, cold[tid][i]) with the "
                    "cold RECORD (not its recorded_vector), so its `reg` set is empty by "
                    "construction and its clean count equals its target count. The re-derived column "
                    "tests the registered clause ('no previously passing coupled property regresses') "
                    "against the draw's own cold VECTOR. Reported, not repaired: the gate is frozen "
                    "and any edit after results exist needs sign-off (LAB_RULES section 9); the "
                    "verdict does not depend on the clause (the kill trips before E3b is read).",
            "gate_clean_conversion": gate_clean_printed,
            "rederived_clean_conversion": true_clean,
        },
        "rows": rows,
    }
    import datetime
    out["at_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(args.out, "w") as fh:
        json.dump(out, fh, indent=1, sort_keys=True)

    if not args.quiet:
        hdr = f"{'arm':10} " + " ".join(f"{lb[:12]:>13}" for lb in LABELS)
        print(hdr)
        for arm in G.HOT_ARMS:
            print(f"{arm:10} " + " ".join(f"{per_arm[arm][lb]:>13}" for lb in LABELS))
        print(f"\nper-arm regressed properties (against the draw's own cold vector):")
        for arm in G.HOT_ARMS:
            print(f"  {arm:10} " + ", ".join(f"{p.split('_')[1]}={c}" for p, c in
                                             sorted(regressed_props[arm].items())) or "  none")
        print(f"\nclean_conversion: gate prints {gate_clean_printed} | re-derived {true_clean}")
        print(f"union satisfied (any arm): "
              f"{sum(1 for r in rows if r['union_satisfied'])}/{len(rows)} arm-draw rows; "
              f"evaluable draws {evaluable}")
        print(f"receipt: {os.path.relpath(args.out, LAB)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
