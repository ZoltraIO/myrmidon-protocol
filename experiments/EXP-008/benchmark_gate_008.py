"""EXP-008 promotion gate. Keeper: evaluates G-1..G-6 + consistency, prints GRADUATE / PARK / CLOSE.

Pre-registered gate: thresholds below are byte-identical to experiments/EXP-008/brief.md
section 4 (transcribed from SYN-004 section 4, frozen before any live run). Per LAB_RULES
section 9, editing this verdict math after results exist needs sign-off.

Reads:
  experiments/EXP-008/results.json   (live-run records, schema in results.template_008.json)
  experiments/EXP-008/tasks/FREEZE.json (snapshot seal, written by scripts/freeze_exp008.py)

Does:
  1. Verifies the seal: re-hashes F-01/F-02 attempt-1/attempt-2 with the keeper's
     own exclusion rules (imported from scripts/freeze_exp008.py, single source of
     truth). Any mismatch -> TAMPERED, no verdict.
  2. Evaluates G-1, G-2c, G-3c, G-4, G-5, G-6 across the 4 task-attempts, plus the
     G-2/G-7 consistency check (one cost multiple across both tasks, or a written
     reason in results.json meta.cost_multiple_reason).
  3. Reports the unshown-trap-survival binary (attempt-2 recovery per arm, both arms
     on identical redacted rules) and the kill condition (C attempt-2 cost ~= C
     attempt-1 cost within KILL_TOLERANCE -> CLOSE, null finding, hill kept as
     memory research).

Verdict mapping (brief section 4):
  kill tripped            -> CLOSE (hill carries nothing measurable; log the null)
  all gates pass          -> GRADUATE (C hot hill becomes hill-v3 candidate)
  otherwise               -> PARK (colony stays memory research)

Usage:
  python3 experiments/EXP-008/benchmark_gate_008.py [results.json]
  (default path: experiments/EXP-008/results.json)

Exit codes: 0 GRADUATE, 1 PARK, 2 CLOSE, 3 TAMPERED-or-ERROR.
This script judges runs; it never runs tasks, never writes hill state.
"""

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
EXP = LAB / "experiments" / "EXP-008"
TASKS = EXP / "tasks"

# --- Pre-registered constants (brief section 4; sign-off required to change) ---
TASK_IDS = ("F-01", "F-02")
ATTEMPTS = ("attempt-1", "attempt-2")
SUCCESS_FLOOR = 0.75          # G-1: C >= 3/4 across the 4 task-attempts
COST_MULTIPLE = 1.5           # G-2c: C cost-per-solved <= 1.5x A cost-per-solved
KILL_TOLERANCE = 0.15         # kill: |C_a2 - C_a1| / C_a1 < 0.15 means ~=

sys.path.insert(0, str(LAB / "scripts"))
import freeze_exp008  # noqa: E402  (keeper of hash + exclusion rules)


# ---------------------------------------------------------------- seal check

def verify_seal(freeze):
    """Re-hash frozen snapshots, compare to FREEZE.json. Returns list of problems."""
    problems = []
    for snap in freeze_exp008.SNAPSHOTS:
        try:
            _, dh = freeze_exp008.digest_dir(TASKS / snap)
        except FileNotFoundError:
            problems.append(f"{snap}: directory missing")
            continue
        if dh != freeze["snapshots"][snap]["hash"]:
            problems.append(f"{snap}: hash mismatch (snapshot edited after freeze?)")
    return problems


# ---------------------------------------------------------------- gate math

def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def cost_per_solved(recs):
    """Total cost / solved count. Retry cost counts — no best-case denominators."""
    solved = sum(r["success"] for r in recs)
    total = sum(r["cost_usd"] for r in recs)
    if solved == 0:
        return None  # undefined: solved nothing
    return total / solved


def evaluate(results):
    """Returns (gates, verdict, notes). gates = list of (id, passed, detail)."""
    t = results["tasks"]
    # 4 task-attempt records per arm, in fixed order.
    A = [t[tid][att]["A"] for tid in TASK_IDS for att in ATTEMPTS]
    C = [t[tid][att]["C"] for tid in TASK_IDS for att in ATTEMPTS]

    a_rate = mean([r["success"] for r in A])
    c_rate = mean([r["success"] for r in C])
    a_cps = cost_per_solved(A)
    c_cps = cost_per_solved(C)
    a_rec = mean([r["recovery"] for r in A])
    c_rec = mean([r["recovery"] for r in C])
    c_unsup = sum(r["unsupported_completions"] for r in C)
    a_dup = mean([r["duplication"] for r in A])
    c_dup = mean([r["duplication"] for r in C])
    a_div = mean([r["diversity"] for r in A])
    c_div = mean([r["diversity"] for r in C])
    c_cov_min = min(r["reasoning_coverage"] for r in C)

    gates = []
    gates.append(("G-1 success",
                  c_rate >= a_rate and c_rate >= SUCCESS_FLOOR,
                  f"C {c_rate:.2f} vs A {a_rate:.2f}, floor {SUCCESS_FLOOR:.2f}"))
    if a_cps is None:
        g2_pass, g2_detail = (c_cps is not None,
                              f"A solved 0/4 — pass iff C solved any (C cps "
                              f"{'%.6f' % c_cps if c_cps is not None else 'n/a'})")
    elif c_cps is None:
        g2_pass, g2_detail = False, f"C solved 0/4 (A cps ${a_cps:.6f})"
    else:
        g2_pass = c_cps <= COST_MULTIPLE * a_cps
        g2_detail = f"C ${c_cps:.6f} vs {COST_MULTIPLE}xA ${COST_MULTIPLE * a_cps:.6f}"
    gates.append(("G-2c cost-per-solved", g2_pass, g2_detail))
    gates.append(("G-3c recovery",
                  c_rec >= a_rec,
                  f"C {c_rec:.2f} vs A {a_rec:.2f}"))

    # Unshown-trap survival (reported binary, not a gate): attempt-2 recovery per
    # arm with trap text redacted from BOTH arms' rules.
    a_a2 = mean([t[tid]["attempt-2"]["A"]["recovery"] for tid in TASK_IDS])
    c_a2 = mean([t[tid]["attempt-2"]["C"]["recovery"] for tid in TASK_IDS])
    survival_note = (f"unshown-trap survival (attempt-2 recovery, redacted rules): "
                     f"C {c_a2:.2f}, A {a_a2:.2f}")

    gates.append(("G-4 unsupported",
                  c_unsup == 0,
                  f"C total unsupported {c_unsup}"))
    gates.append(("G-5 duplication",
                  c_dup <= a_dup,
                  f"C {c_dup:.2f} vs A {a_dup:.2f}"))
    gates.append(("G-6 diversity",
                  c_div >= a_div,
                  f"C {c_div:.2f} vs A {a_div:.2f}"))
    gates.append(("G-traces reasoning",
                  c_cov_min >= 1.0,
                  f"C min reasoning coverage {c_cov_min:.3f} (need 1.000)"))

    # G-2/G-7 consistency: one cost multiple across both tasks, or an explicit
    # written reason for the difference (results.json meta.cost_multiple_reason).
    mults = {}
    for tid in TASK_IDS:
        ta = [t[tid][att]["A"] for att in ATTEMPTS]
        tc = [t[tid][att]["C"] for att in ATTEMPTS]
        ta_cps, tc_cps = cost_per_solved(ta), cost_per_solved(tc)
        if ta_cps is None and tc_cps is not None:
            mults[tid] = 0.0  # colony solved what the baseline could not
        elif ta_cps is None or tc_cps is None:
            mults[tid] = None  # undefined: neither solved
        else:
            mults[tid] = tc_cps / ta_cps if ta_cps > 0 else None
    reason = (results.get("meta", {}).get("cost_multiple_reason") or "").strip()
    defined = {k: v for k, v in mults.items() if v is not None}
    if defined and all(v <= COST_MULTIPLE for v in defined.values()) and len(defined) == 2:
        cons_pass = True
        cons_detail = "one multiple holds on both tasks: " + ", ".join(
            f"{k} {v:.2f}x" for k, v in sorted(defined.items()))
    elif reason:
        cons_pass = True
        cons_detail = ("multiples differ by written reason: " + ", ".join(
            f"{k} {'%.2fx' % v if v is not None else 'undef'}"
            for k, v in sorted(mults.items())) + f" — reason: {reason}")
    else:
        cons_pass = False
        cons_detail = ("multiples differ with no written reason: " + ", ".join(
            f"{k} {'%.2fx' % v if v is not None else 'undef'}"
            for k, v in sorted(mults.items())))
    gates.append(("G-consistency cost-multiple", cons_pass, cons_detail))

    # Kill condition: C attempt-2 cost ~= attempt-1 cost -> hill carries nothing.
    c_a1_cost = mean([t[tid]["attempt-1"]["C"]["cost_usd"] for tid in TASK_IDS])
    c_a2_cost = mean([t[tid]["attempt-2"]["C"]["cost_usd"] for tid in TASK_IDS])
    if c_a1_cost > 0:
        kill_tripped = abs(c_a2_cost - c_a1_cost) / c_a1_cost < KILL_TOLERANCE
    else:
        kill_tripped = (c_a2_cost == 0)
    kill_detail = (f"C attempt-2 mean ${c_a2_cost:.6f} vs attempt-1 mean "
                   f"${c_a1_cost:.6f} (tolerance {KILL_TOLERANCE:.0%})")

    notes = [survival_note, ("KILL TRIPPED: " if kill_tripped else "kill clear: ") + kill_detail]

    all_pass = all(p for _, p, _ in gates)
    if kill_tripped:
        verdict = "CLOSE"
        notes.append("null finding: hot hill carries nothing measurable; keep hill as memory research")
    elif all_pass:
        verdict = "GRADUATE"
        notes.append("C hot hill graduates to hill-v3 candidate")
    else:
        verdict = "PARK"
        notes.append("colony stays memory research")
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
        print(f"ERROR: results file is not valid JSON: {e}")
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
        print("Any snapshot edit after freeze = new EXP number. No verdict.")
        return 3
    print("SEAL CHECK: INTACT (F-01/F-02 attempt-1/attempt-2 match FREEZE.json)")

    try:
        gates, verdict, notes = evaluate(results)
    except KeyError as e:
        print(f"ERROR: results file missing field {e} (see results.template_008.json)")
        return 3

    print("\nGATE:")
    for gid, passed, detail in gates:
        print(f"  [{'PASS' if passed else 'FAIL'}] {gid}: {detail}")
    for n in notes:
        print(f"  (i) {n}")
    print(f"\nVERDICT: {verdict}")
    return {"GRADUATE": 0, "PARK": 1, "CLOSE": 2}[verdict]


if __name__ == "__main__":
    sys.exit(main())
