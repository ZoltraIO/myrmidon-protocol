"""EXP-007 promotion gate. Keeper: evaluates G-1..G-7, prints PROMOTE / TUNE / PARK.

Reads:
  experiments/EXP-007/results.json   (live-run records, schema in results.template.json)
  experiments/EXP-007/tasks/FREEZE.json (frozen seal, written by scripts/freeze_exp007.py)

Does:
  1. Verifies the seal: re-hashes open tasks T-01..T-04 and holdout H-01/H-02
     with the keeper's own exclusion rules (imported from scripts/freeze_exp007.py,
     single source of truth). Any mismatch -> TAMPERED, no verdict.
  2. Evaluates G-1..G-6 on the open-set means, G-7 on the holdout.
  3. Prints per-gate PASS/FAIL with numbers, then one verdict line.

Verdict mapping (code is authoritative; benchmark.md section 5's older
TUNE-vs-PARK wording by pass-count is superseded):
  all gates pass            -> PROMOTE (hill-v3 candidate, Queen v0 tuning begins)
  K-1 tripped OR passes exhausted (used >= 2) -> PARK (colony arm parked,
     hill kept as memory research)
  otherwise                 -> TUNE (one mechanism fix + one re-run allowed)
  K-1 park line: C mean cost > 3x A mean cost with no recovery/diversity edge
     -> PARK regardless of tuning passes remaining.

Usage:
  python3 experiments/EXP-007/benchmark_gate.py [results.json]
  (default path: experiments/EXP-007/results.json)

Exit codes: 0 PROMOTE, 1 TUNE, 2 PARK, 3 TAMPERED-or-ERROR.
This script judges runs; it never runs tasks, never touches the sim
(evaluations/bench.py stays retired), never writes hill state.
"""

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
EXP = LAB / "experiments" / "EXP-007"
TASKS = EXP / "tasks"
HOLDOUT = Path("/Users/calebkotz/.hermes/myrmidon-holdout/EXP-007")

OPEN_IDS = ("T-01", "T-02", "T-03", "T-04")
HOLDOUT_IDS = ("H-01", "H-02")
MAX_TUNING_PASSES = 2

sys.path.insert(0, str(LAB / "scripts"))
import freeze_exp007  # noqa: E402  (keeper of hash + exclusion rules)


# ---------------------------------------------------------------- seal check

def verify_seal(freeze):
    """Re-hash frozen trees, compare to FREEZE.json. Returns list of problems."""
    problems = []
    for tid in OPEN_IDS:
        try:
            _, dh = freeze_exp007.digest_dir(TASKS / tid)
        except FileNotFoundError:
            problems.append(f"open {tid}: directory missing")
            continue
        if dh != freeze["open"][tid]["hash"]:
            problems.append(f"open {tid}: hash mismatch (frozen tasks edited?)")
    for hid in HOLDOUT_IDS:
        try:
            _, dh = freeze_exp007.digest_dir(HOLDOUT / hid)
        except FileNotFoundError:
            problems.append(f"holdout {hid}: sealed dir missing")
            continue
        if dh != freeze["holdout"][hid]["hash"]:
            problems.append(f"holdout {hid}: hash mismatch (seal broken?)")
    return problems


# ---------------------------------------------------------------- gate math

def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def evaluate(results):
    """Returns (gates, verdict, notes). gates = list of (id, passed, detail)."""
    op = results["open"]
    ho = results.get("holdout", {})
    passes_used = int(results.get("meta", {}).get("tuning_passes_used", 0))

    A = [op[t]["A"] for t in OPEN_IDS]
    B = [op[t]["B"] for t in OPEN_IDS]
    C = [op[t]["C"] for t in OPEN_IDS]

    a_rate, b_rate, c_rate = mean([r["success"] for r in A]), mean([r["success"] for r in B]), mean([r["success"] for r in C])
    a_cost, c_cost = mean([r["cost_usd"] for r in A]), mean([r["cost_usd"] for r in C])
    a_rec = mean([r["recovery"] for r in A])
    c_rec = mean([r["recovery"] for r in C])
    b_dup, c_dup = mean([r["duplication"] for r in B]), mean([r["duplication"] for r in C])
    c_unsup = sum(r["unsupported_completions"] for r in C)
    c_cov_min = min(r["reasoning_coverage"] for r in C)
    a_div = mean([r["diversity"] for r in A])
    c_div = mean([r["diversity"] for r in C])

    gates = []
    gates.append(("G-1 success",
                  c_rate >= max(a_rate, b_rate) and c_rate >= 0.75,
                  f"C {c_rate:.2f} vs best baseline {max(a_rate, b_rate):.2f}, floor 0.75"))
    gates.append(("G-2 cost",
                  c_cost <= 1.5 * a_cost,
                  f"C ${c_cost:.6f} vs 1.5xA ${1.5 * a_cost:.6f}"))
    gates.append(("G-3 recovery",
                  c_rec > a_rec,
                  f"C {c_rec:.2f} vs A {a_rec:.2f}"))
    gates.append(("G-4 duplication",
                  c_dup <= b_dup,
                  f"C {c_dup:.2f} vs B {b_dup:.2f}"))
    gates.append(("G-5 unsupported",
                  c_unsup == 0,
                  f"C total unsupported {c_unsup}"))
    gates.append(("G-6 traces",
                  c_cov_min >= 1.0,
                  f"C min reasoning coverage {c_cov_min:.3f} (need 1.000)"))

    # G-7 holdout: C success >= A success AND C cost <= 2x A cost.
    ha = [ho[h]["A"] for h in HOLDOUT_IDS]
    hc = [ho[h]["C"] for h in HOLDOUT_IDS]
    ha_rate, hc_rate = mean([r["success"] for r in ha]), mean([r["success"] for r in hc])
    ha_cost, hc_cost = mean([r["cost_usd"] for r in ha]), mean([r["cost_usd"] for r in hc])
    gates.append(("G-7 holdout",
                  hc_rate >= ha_rate and hc_cost <= 2.0 * ha_cost,
                  f"C {hc_rate:.2f}/${hc_cost:.6f} vs A {ha_rate:.2f}/${ha_cost:.6f} (2xA ${2.0 * ha_cost:.6f})"))

    notes = []
    k1_edge = (c_rec > a_rec) or (c_div > a_div)
    k1_tripped = c_cost > 3.0 * a_cost and not k1_edge
    if k1_tripped:
        notes.append(f"K-1 park line tripped: C ${c_cost:.2f} > 3xA ${3.0 * a_cost:.2f}"
                     f" with no recovery/diversity edge (rec {c_rec:.2f}/{a_rec:.2f}, div {c_div:.2f}/{a_div:.2f})")

    all_pass = all(p for _, p, _ in gates)
    if all_pass and not k1_tripped:
        verdict = "PROMOTE"
    elif k1_tripped or passes_used >= MAX_TUNING_PASSES:
        verdict = "PARK"
    else:
        verdict = "TUNE"
    notes.append(f"tuning passes used: {passes_used}/{MAX_TUNING_PASSES}")
    return gates, verdict, notes


# ---------------------------------------------------------------- main

def main():
    res_path = Path(sys.argv[1]) if len(sys.argv) > 1 else (EXP / "results.json")
    try:
        results = json.loads(res_path.read_text())
    except FileNotFoundError:
        print(f"ERROR: no results file at {res_path} (live runs not done yet?)")
        return 3
    except json.JSONDecodeError as e:
        print(f"ERROR: results.json is not valid JSON: {e}")
        return 3

    try:
        freeze = json.loads((TASKS / "FREEZE.json").read_text())
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"ERROR: cannot read FREEZE.json: {e}")
        return 3

    problems = verify_seal(freeze)
    if problems:
        print("SEAL CHECK: TAMPERED")
        for p in problems:
            print(f"  ! {p}")
        print("Any task edit after freeze = new EXP number. No verdict.")
        return 3
    print("SEAL CHECK: INTACT (T-01..T-04 + H-01/H-02 match FREEZE.json)")

    try:
        gates, verdict, notes = evaluate(results)
    except KeyError as e:
        print(f"ERROR: results.json missing field {e} (see results.template.json)")
        return 3

    print("\nGATE:")
    for gid, passed, detail in gates:
        print(f"  [{'PASS' if passed else 'FAIL'}] {gid}: {detail}")
    for n in notes:
        print(f"  (i) {n}")
    print(f"\nVERDICT: {verdict}")
    return {"PROMOTE": 0, "TUNE": 1, "PARK": 2}[verdict]


if __name__ == "__main__":
    sys.exit(main())
