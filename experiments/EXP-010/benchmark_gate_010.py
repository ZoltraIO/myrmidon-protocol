"""EXP-010 promotion gate. Keeper: evaluates A-0 + H-1..H-4 + the kill condition, prints
GRADUATE / PARK / CLOSE / INCONCLUSIVE.

Pre-registered gate: thresholds AND evaluation order below are byte-identical to
experiments/EXP-010/brief.md section 4 (committed before any live run). Per LAB_RULES
section 9, editing this verdict math after results exist needs sign-off.

Reads:
  experiments/EXP-010/results.json        (live-run records; schema in results.template_010.json)
  experiments/EXP-010/tasks/FREEZE.json   (snapshot seal, written by scripts/freeze_exp010.py)

Does:
  1. Verifies the seal: re-hashes J-01/J-02 attempt-1/attempt-2 with the keeper's own
     exclusion rules (imported from scripts/freeze_exp010.py, single source of truth).
     Any mismatch -> TAMPERED, no verdict.
  2. Evaluates A-0 (admission precondition), then H-1 recovery parity, H-2 cheapness,
     H-4 discipline, reports H-3.
  3. Reports the kill condition (on EVERY task A-hot success == A-cold success AND
     A-hot cost ~= A-cold cost within KILL_TOLERANCE -> CLOSE, HYP-011 rejected).

Arm labels (brief section 3): attempt-1 A = A-cold (solo), C = C-cold (colony);
attempt-2 A = A-hot (solo handed the identical attempt-1 failure record), C = C-hot
(colony on the hot hill, handed the SAME record).

A-0 (brief section 4/5, SYN-006 section 5): the experiment is only admissible if a cold
SOLO demonstrably FAILed every admitted snapshot's checker. Recorded per snapshot as
meta.cold_baseline[task] == "FAIL". If A-0 is unmet the gate returns INCONCLUSIVE and can
never print PASS. A second, independent INCONCLUSIVE route: cold_failed (derived from the
attempt-1 SOLO records, not from meta) is empty -- a ceiling baseline makes H-1 vacuously
true, so the honest output is INCONCLUSIVE, never PASS. BOTH routes are checked before any
pass/fail maths, so a ceiling run cannot be argued into a promotion.

Cost semantics (brief section 4, H-2): each arm's total spend across BOTH attempts divided
by the number of solved task-attempts in that arm. Retry cost counts -- no best-case
denominators. Same semantics as EXP-008 G-2c / EXP-009 H-2.

Verdict mapping (brief section 4):
  A-0 unmet OR cold_failed empty -> INCONCLUSIVE (diagnostic; never a promotion)
  kill tripped OR refuted       -> CLOSE (HYP-011 rejected)
  H-1, H-2 and H-4 hold         -> GRADUATE (failure-lineage as an artifact-layer design,
                                   conditioned on a genuinely failing trap)
  otherwise                     -> PARK (inconclusive)

Implementation note: H-4 is read as blocking (it can withhold a GRADUATE, it cannot force a
CLOSE; kill and refutation own CLOSE), carried forward from EXP-009 where it was verified
against fixtures. H-3 is reported, not gating.

Usage:
  python3 experiments/EXP-010/benchmark_gate_010.py [results.json]
  (default path: experiments/EXP-010/results.json)

Exit codes: 0 GRADUATE, 1 PARK, 2 CLOSE, 3 TAMPERED-or-ERROR, 4 INCONCLUSIVE.
Exit 4 is NOT a promotion -- a wrapper script must treat it as a diagnostic.
This script judges runs; it never runs tasks, never writes hill state.
"""

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
EXP = LAB / "experiments" / "EXP-010"
TASKS = EXP / "tasks"

# --- Pre-registered constants (brief section 4; sign-off required to change) ---
TASK_IDS = ("J-01", "J-02")
ATTEMPTS = ("attempt-1", "attempt-2")
COST_RATIO = 0.5              # H-2: A-hot cost-per-solved <= 0.5 x C-hot cost-per-solved
KILL_TOLERANCE = 0.15         # kill: |A_hot - A_cold| / A_cold < 0.15 means ~=
A0_REQUIRED = "FAIL"          # A-0: admitted snapshots record a cold-solo FAIL
VERDICT_EXIT = {"GRADUATE": 0, "PARK": 1, "CLOSE": 2, "INCONCLUSIVE": 4}

sys.path.insert(0, str(LAB / "scripts"))
import freeze_exp010  # noqa: E402  (keeper of hash + exclusion rules)


# ---------------------------------------------------------------- seal check

def verify_seal(freeze):
    """Re-hash frozen snapshots, compare to FREEZE.json. Returns list of problems."""
    problems = []
    for snap in freeze_exp010.SNAPSHOTS:
        try:
            _, dh = freeze_exp010.digest_dir(TASKS / snap)
        except FileNotFoundError:
            problems.append(f"{snap}: directory missing")
            continue
        if dh != freeze["snapshots"][snap]["hash"]:
            problems.append(f"{snap}: hash mismatch (snapshot edited after freeze?)")
    return problems


# ---------------------------------------------------------------- A-0 precondition

def a0_status(results):
    """Admission precondition (brief section 4 / 5).

    Returns ("ok"|"unmet"|"error", detail, problems).
    Missing/!dict meta.cold_baseline is a schema ERROR (exit 3); a present value that is
    not A0_REQUIRED is an unmet precondition (INCONCLUSIVE, exit 4).
    """
    cb = results.get("meta", {}).get("cold_baseline")
    if not isinstance(cb, dict):
        return "error", "", ["meta.cold_baseline missing or not an object (schema; see results.template_010.json)"]
    problems = [f"{tid}: cold_baseline={cb.get(tid)!r} (need {A0_REQUIRED!r})"
                for tid in TASK_IDS if cb.get(tid) != A0_REQUIRED]
    detail = "cold_baseline " + ", ".join(f"{tid}={cb.get(tid)!r}" for tid in TASK_IDS)
    return ("unmet" if problems else "ok"), detail, problems


# ---------------------------------------------------------------- gate math

def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def cost_per_solved(recs):
    """Total cost / solved count across the arm's records. Retry cost counts."""
    solved = sum(r["success"] for r in recs)
    total = sum(r["cost_usd"] for r in recs)
    if solved == 0:
        return None  # undefined: solved nothing
    return total / solved


def evaluate(results):
    """Returns (gates, verdict, notes). gates = list of (id, passed, detail).

    May return verdict INCONCLUSIVE before evaluating H-1..H-4 (brief section 4 order:
    A-0 first, then the ceiling route, then the maths).
    """
    t = results["tasks"]
    # Both attempts per arm, fixed order: (J-01 a1, J-01 a2, J-02 a1, J-02 a2).
    A = [t[tid][att]["A"] for tid in TASK_IDS for att in ATTEMPTS]
    C = [t[tid][att]["C"] for tid in TASK_IDS for att in ATTEMPTS]
    A_cold = [t[tid]["attempt-1"]["A"] for tid in TASK_IDS]
    A_hot = [t[tid]["attempt-2"]["A"] for tid in TASK_IDS]
    C_hot = [t[tid]["attempt-2"]["C"] for tid in TASK_IDS]

    notes = []

    # ---- A-0: admission precondition. Runs FIRST, gates everything. ----
    a0_state, a0_detail, a0_problems = a0_status(results)
    gates = [("A-0 cold-baseline admission", a0_state == "ok",
              a0_detail + ("; admitted, cold solo FAILed every snapshot"
                           if a0_state == "ok" else "; NOT ADMITTED"))]
    if a0_state == "unmet":
        for p in a0_problems:
            notes.append("A-0: " + p)
        notes.append("INCONCLUSIVE: no admitted cold failure — the recovery question is "
                     "not askable on this substrate, and a ceiling baseline never prints PASS")
        return gates, "INCONCLUSIVE", notes

    # ---- cold_failed from the attempt-1 SOLO records (never from meta) ----
    cold_failed = [tid for tid in TASK_IDS if not t[tid]["attempt-1"]["A"]["success"]]

    # Ceiling route: with no cold failure the parity clause would be vacuously true. Hold
    # H-1 at FAIL ("void") and return INCONCLUSIVE — never PASS (SYN-006 section 5).
    if not cold_failed:
        gates.append(("H-1 recovery parity", False,
                      "cold solo passed every task — recovery question VOID (ceiling baseline)"))
        notes.append("INCONCLUSIVE: the cold solo passed every task, so H-1 has nothing to "
                     "test — a ceiling baseline is not evidence and never prints PASS")
        return gates, "INCONCLUSIVE", notes

    a_cps = cost_per_solved(A)
    c_cps = cost_per_solved(C)

    # ---- H-1 recovery parity (gating, conditional) ----
    a_hot_succ = sum(r["success"] for r in A_hot)
    c_hot_succ = sum(r["success"] for r in C_hot)
    h1a = a_hot_succ >= c_hot_succ
    missed = [tid for tid in cold_failed if not t[tid]["attempt-2"]["A"]["success"]]
    h1b = not missed
    h1 = h1a and h1b
    h1_detail = (f"A-hot {a_hot_succ}/2 vs C-hot {c_hot_succ}/2; "
                 f"cold-failed (solo) {cold_failed}, "
                 + (f"A-hot missed {missed}" if missed else "A-hot solved all of them"))
    gates.append(("H-1 recovery parity", h1, h1_detail))

    # ---- H-2 cheapness (gating) ----
    if a_cps is None:
        h2, h2_detail = False, "A arm solved 0 task-attempts (cost-per-solved undefined)"
    elif c_cps is None:
        h2, h2_detail = True, f"A ${a_cps:.6f}; C solved 0 (C cost-per-solved undefined/infinite)"
    else:
        h2 = a_cps <= COST_RATIO * c_cps
        h2_detail = (f"A ${a_cps:.6f} vs {COST_RATIO}xC ${COST_RATIO * c_cps:.6f} "
                     f"(A/C = {a_cps / c_cps:.2f}x)")
    gates.append(("H-2 cheapness", h2, h2_detail))

    # ---- H-4 discipline ----
    cov_min = min(r["reasoning_coverage"] for r in A + C)
    c_unsup = sum(r["unsupported_completions"] for r in C)
    a_hot_dup = mean([r["duplication"] for r in A_hot])
    a_cold_dup = mean([r["duplication"] for r in A_cold])
    c_hot_dup = mean([r["duplication"] for r in C_hot])
    r_cov = next((r for r in A + C if r["reasoning_coverage"] < 1.0), None)
    gates.append(("H-4a traces", cov_min >= 1.0,
                  f"min reasoning coverage {cov_min:.3f} over all 8 runs (need 1.000)"
                  + (f"; low record: success={r_cov['success']}" if r_cov else "")))
    gates.append(("H-4b unsupported", c_unsup == 0, f"C total unsupported {c_unsup}"))
    gates.append(("H-4c duplication", a_hot_dup <= a_cold_dup,
                  f"A-hot {a_hot_dup:.2f} vs A-cold {a_cold_dup:.2f}"))
    h4 = all(passed for gid, passed, _ in gates if gid.startswith("H-4"))

    # ---- H-3 lineage lever (reported, not gating) ----
    h3_rows = []
    for tid in TASK_IDS:
        ac = t[tid]["attempt-1"]["A"]["success"]
        ah = t[tid]["attempt-2"]["A"]["success"]
        cc = t[tid]["attempt-1"]["C"]["success"]
        ch = t[tid]["attempt-2"]["C"]["success"]
        h3_rows.append(f"{tid}: A-cold {'PASS' if ac else 'FAIL'} -> A-hot {'PASS' if ah else 'FAIL'}; "
                       f"C-cold {'PASS' if cc else 'FAIL'} -> C-hot {'PASS' if ch else 'FAIL'}")

    # ---- kill condition: on every task, A-hot ~= A-cold (success and cost) ----
    kill_rows, kill_all = [], True
    for tid in TASK_IDS:
        ac, ah = t[tid]["attempt-1"]["A"], t[tid]["attempt-2"]["A"]
        same_succ = ac["success"] == ah["success"]
        drift = (abs(ah["cost_usd"] - ac["cost_usd"]) / ac["cost_usd"]
                 if ac["cost_usd"] > 0 else (0.0 if ah["cost_usd"] == 0 else 1.0))
        tripped_here = same_succ and drift < KILL_TOLERANCE
        kill_rows.append(f"{tid} success {ac['success']}=={ah['success']}, cost drift {drift:.1%}")
        kill_all = kill_all and tripped_here
    kill_msg = (("KILL TRIPPED: lineage moves the solo nothing — " + "; ".join(kill_rows))
                if kill_all else ("kill clear — " + "; ".join(kill_rows)))

    # ---- refutation: C-hot passes a task A-hot fails ----
    refuted = [tid for tid in TASK_IDS
               if t[tid]["attempt-2"]["C"]["success"] and not t[tid]["attempt-2"]["A"]["success"]]

    notes = ["H-3 lineage lever (reported): " + " | ".join(h3_rows),
             "diversity (reported): A-hot " + f"{mean([r['diversity'] for r in A_hot]):.2f}"
             + " vs C-hot " + f"{mean([r['diversity'] for r in C_hot]):.2f}",
             kill_msg]
    if refuted:
        notes.append(f"REFUTED: C-hot recovered task(s) A-hot failed — {refuted}")

    if kill_all or refuted:
        verdict = "CLOSE"
        notes.append("HYP-011 rejected: recovery is colony-structural (or lineage moves the solo nothing)")
    elif h1 and h2 and h4:
        verdict = "GRADUATE"
        notes.append("failure-lineage graduates as an artifact-layer design, conditioned on a "
                     "genuinely failing trap (one cheap reader, no colony)")
    elif h1 and h2 and not h4:
        verdict = "PARK"
        notes.append("H-1/H-2 hold but H-4 discipline failed — blocked from GRADUATE "
                     "(brief section 4 lists H-4 in the confirmed-iff set)")
    else:
        verdict = "PARK"
        notes.append("inconclusive: colony stays memory research")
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

    # A-0 shape errors surface before anything else (no seal needed to spot a bad record).
    a0_state, _, a0_problems = a0_status(results)
    if a0_state == "error":
        print("ERROR: A-0 record unreadable")
        for p in a0_problems:
            print(f"  ! {p}")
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
    print("SEAL CHECK: INTACT (J-01/J-02 attempt-1/attempt-2 match FREEZE.json)")

    try:
        gates, verdict, notes = evaluate(results)
    except KeyError as e:
        print(f"ERROR: results file missing field {e} (see results.template_010.json)")
        return 3

    print("\nGATE:")
    for gid, passed, detail in gates:
        print(f"  [{'PASS' if passed else 'FAIL'}] {gid}: {detail}")
    for n in notes:
        print(f"  (i) {n}")
    print(f"\nVERDICT: {verdict}")
    if verdict == "INCONCLUSIVE":
        print("(diagnostic only — not a promotion)")
    return VERDICT_EXIT[verdict]


if __name__ == "__main__":
    sys.exit(main())
