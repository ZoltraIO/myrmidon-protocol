"""EXP-011 promotion gate. Keeper: evaluates A-0 + H-1..H-4 + the kill condition, prints
GRADUATE / PARK / CLOSE / INCONCLUSIVE.

Pre-registered gate: thresholds AND evaluation order below are byte-identical to
experiments/EXP-011/brief.md section 4 (committed before any live run). Per LAB_RULES
section 9, editing this verdict math after results exist needs sign-off.

WHAT IS NEW IN EXP-011 (all pre-results, by design rather than by post-hoc edit):
  * the arm set is the two pre-registered knobs -- record form (R1 reason-only vs R2
    reason+artifact) and colony ratio (retry-capable workers<regions vs single-pass
    workers==regions) -- so the schema carries explicit arm labels and the maths reads
    them by name (cold.A / cold.C_retry / cold.C_single, hot.A_R1 / hot.A_R2 /
    hot.C_retry / hot.C_single);
  * EXP-010's two permanent anti-gaming invariants are carried forward unchanged
    (declared sets must equal derived sets; both are schema errors, exit 3);
  * EXP-010's park-and-continue registration is carried forward: the scored set is the
    ADMITTED set derived from the seal's own snapshot list + meta.cold_baseline, never a
    hardcoded task pair.

Reads:
  experiments/EXP-011/results.json        (live-run records; schema in results.template_011.json)
  experiments/EXP-011/tasks/FREEZE.json   (snapshot seal, written by scripts/freeze_exp011.py)

Does:
  1. Verifies the seal: re-hashes J-01 attempt-1/attempt-2 with the keeper's own exclusion
     rules (imported from scripts/freeze_exp011.py, single source of truth). Any mismatch ->
     TAMPERED, no verdict.
  2. Evaluates A-0 (admission precondition) over the sealed snapshot set, then H-1, H-2, H-4
     and reports H-3 / H-5 -- all on the ADMITTED set only.
  3. Reports the kill condition and the refutation route.

Arm labels (brief section 3):
  cold: A = A-cold solo (the A-0 probe), C_retry = colony 2 workers / 3 regions,
        C_single = colony 3 workers / 3 regions (EXP-010 geometry, control)
  hot:  A_R1 = solo + R1 reason-only record (treatment), A_R2 = solo + R2 reason+artifact
        (record-form control), C_retry = retry-capable colony on the hot hill + R1,
        C_single = single-pass colony on the hot hill + R1

A-0 (brief sections 4-5): the experiment is only admissible if a cold SOLO demonstrably
FAILed an admitted snapshot's checker. Recorded per snapshot as meta.cold_baseline[task] ==
"FAIL"; a snapshot the cold solo PASSes is PARKED. Zero admitted -> INCONCLUSIVE, never
PASS. Second independent INCONCLUSIVE route: cold_failed (derived from the cold SOLO
records, not from meta) is empty -- a ceiling baseline makes H-1 vacuously true, so the
honest output is INCONCLUSIVE. BOTH routes are checked before any pass/fail maths.

Cost semantics (brief section 4, H-2): each arm's total spend across COLD + HOT divided by
its solved task-attempts. Retry cost counts -- no best-case denominators.

Verdict mapping (brief section 4):
  A-0 unmet OR cold_failed empty -> INCONCLUSIVE (diagnostic; never a promotion)
  kill tripped OR refuted       -> CLOSE (HYP-012 rejected)
  H-1, H-2 and H-4 hold         -> GRADUATE (reason-bearing records adopted as the
                                   failure-memory form; ratio work shifts to the colony)
  otherwise                     -> PARK (inconclusive)

Implementation note: H-4 is blocking (it can withhold a GRADUATE, it cannot force a CLOSE;
kill and refutation own CLOSE), carried forward from EXP-009/010. H-3 and H-5 are reported.

Usage:
  python3 experiments/EXP-011/benchmark_gate_011.py [results.json]
  (default path: experiments/EXP-011/results.json)

Exit codes: 0 GRADUATE, 1 PARK, 2 CLOSE, 3 TAMPERED-or-ERROR, 4 INCONCLUSIVE.
Exit 4 is NOT a promotion -- a wrapper script must treat it as a diagnostic.
This script judges runs; it never runs tasks, never writes hill state.
"""

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
EXP = LAB / "experiments" / "EXP-011"
TASKS = EXP / "tasks"

# --- Pre-registered constants (brief section 4; sign-off required to change) ---
COST_RATIO = 0.5              # H-2: cps(A_hot_R1) <= 0.5 x cps(C_hot_retry)
KILL_TOLERANCE = 0.15         # kill: |A_R1_hot - A_cold| / A_cold < 0.15 means ~=
A0_REQUIRED = "FAIL"          # A-0: admitted snapshots record a cold-solo FAIL
A0_PARKED = "PASS"            # brief section 5: cold solo passed -> parked, not run
COLD_ARMS = ("A", "C_retry", "C_single")
HOT_ARMS = ("A_R1", "A_R2", "C_retry", "C_single")
RETRY_RATIO = "2 workers / 3 regions"      # the ratio knob's treatment cell
SINGLE_RATIO = "3 workers / 3 regions"     # the ratio knob's control cell (EXP-010)
VERDICT_EXIT = {"GRADUATE": 0, "PARK": 1, "CLOSE": 2, "INCONCLUSIVE": 4}

sys.path.insert(0, str(LAB / "scripts"))
import freeze_exp011  # noqa: E402  (keeper of hash + exclusion rules)

# The task universe is the SEALED SNAPSHOT SET, never a hardcoded pair.
SNAPSHOT_IDS = tuple(dict.fromkeys(s.split("/")[0] for s in freeze_exp011.SNAPSHOTS))
TASK_IDS = SNAPSHOT_IDS   # back-compat alias (fixture verifier prints it)


# ---------------------------------------------------------------- seal check

def verify_seal(freeze):
    """Re-hash frozen snapshots, compare to FREEZE.json. Returns list of problems."""
    problems = []
    for snap in freeze_exp011.SNAPSHOTS:
        try:
            _, dh = freeze_exp011.digest_dir(TASKS / snap)
        except FileNotFoundError:
            problems.append(f"{snap}: directory missing")
            continue
        if dh != freeze["snapshots"][snap]["hash"]:
            problems.append(f"{snap}: hash mismatch (snapshot edited after freeze?)")
    return problems


# ---------------------------------------------------------------- A-0 precondition

def a0_status(results):
    """Admission precondition (brief sections 4-5), park-and-continue.

    Returns (state, detail, problems, admitted, parked):
      "error" -- the admission record is unreadable or inconsistent (exit 3)
      "unmet" -- no sealed snapshot was admitted (all parked) -> INCONCLUSIVE (exit 4)
      "ok"    -- >=1 snapshot admitted; H-1..H-4 are evaluated on the admitted set only
    """
    meta = results.get("meta", {})
    cb = meta.get("cold_baseline")
    if not isinstance(cb, dict):
        return "error", "", ["meta.cold_baseline missing or not an object "
                             "(schema; see results.template_011.json)"], [], []
    bad = [f"{tid}: cold_baseline={cb.get(tid)!r} (need {A0_REQUIRED!r} or {A0_PARKED!r})"
           for tid in TASK_IDS if cb.get(tid) not in (A0_REQUIRED, A0_PARKED)]
    if bad:
        return "error", "", bad, [], []
    admitted = [tid for tid in TASK_IDS if cb[tid] == A0_REQUIRED]
    parked = [tid for tid in TASK_IDS if cb[tid] == A0_PARKED]

    # Anti-gaming invariants: the declared sets must equal the derived ones.
    problems = []
    declared_admitted = meta.get("admitted_tasks")
    declared_parked = meta.get("parked_tasks")
    if not isinstance(declared_admitted, list) or sorted(declared_admitted) != sorted(admitted):
        problems.append(f"meta.admitted_tasks={declared_admitted!r} != derived {admitted!r} "
                        "(an admitted snapshot may not be dropped from the maths)")
    if not isinstance(declared_parked, list) or sorted(declared_parked) != sorted(parked):
        problems.append(f"meta.parked_tasks={declared_parked!r} != derived {parked!r} "
                        "(a parked snapshot may not be scored)")
    if problems:
        return "error", "", problems, [], []

    detail = ("admitted [" + (", ".join(f"{t}={cb[t]}" for t in admitted) or "none") + "]"
              + " | parked [" + (", ".join(f"{t}={cb[t]}" for t in parked) or "none") + "]")
    return ("ok" if admitted else "unmet"), detail, [], admitted, parked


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


def _require_records(t, admitted):
    """Fail loudly (ValueError -> exit 3) on a missing or unfilled record. The template
    ships nulls; a null reaching the maths means the live run was not scored."""
    for tid in admitted:
        for phase, arms in (("cold", COLD_ARMS), ("hot", HOT_ARMS)):
            for arm in arms:
                try:
                    rec = t[tid][phase][arm]
                except KeyError as e:
                    raise ValueError(f"results.tasks missing {tid}/{phase}/{arm} ({e})") from None
                for field in ("success", "cost_usd", "reasoning_coverage", "duplication",
                              "unsupported_completions", "diversity"):
                    if rec.get(field) is None:
                        raise ValueError(f"results.tasks.{tid}.{phase}.{arm}.{field} is null "
                                         "(live run not scored?)")


def evaluate(results):
    """Returns (gates, verdict, notes). gates = list of (id, passed, detail).

    May return verdict INCONCLUSIVE before evaluating H-1..H-4 (brief section 4 order:
    A-0 first, then the ceiling route, then the maths). Raises ValueError if the A-0
    record is inconsistent (main maps that to exit 3).
    """
    notes = []

    # ---- A-0: admission precondition. Runs FIRST, gates everything. ----
    a0_state, a0_detail, a0_problems, admitted, parked = a0_status(results)
    if a0_state == "error":
        raise ValueError("A-0 record inconsistent: " + "; ".join(a0_problems))
    gates = [("A-0 cold-baseline admission", a0_state == "ok",
              a0_detail + ("; admitted set carries the experiment"
                           if a0_state == "ok" else "; NOT ADMITTED"))]
    if parked:
        notes.append("A-0 parked (cold solo PASSed the frozen checker; brief section 5, "
                     "no spend): " + ", ".join(parked))
    if a0_state == "unmet":
        notes.append("INCONCLUSIVE: no sealed snapshot was admitted — every cold solo "
                     "passed, so the reason question is not askable on this substrate, "
                     "and a ceiling baseline never prints PASS")
        return gates, "INCONCLUSIVE", notes

    # Scope every gate below to the ADMITTED set (brief section 5).
    t = results["tasks"]
    _require_records(t, admitted)

    cold_A = [t[tid]["cold"]["A"] for tid in admitted]
    cold_Cretry = [t[tid]["cold"]["C_retry"] for tid in admitted]
    cold_Csingle = [t[tid]["cold"]["C_single"] for tid in admitted]
    hot_A_R1 = [t[tid]["hot"]["A_R1"] for tid in admitted]
    hot_A_R2 = [t[tid]["hot"]["A_R2"] for tid in admitted]
    hot_Cretry = [t[tid]["hot"]["C_retry"] for tid in admitted]
    hot_Csingle = [t[tid]["hot"]["C_single"] for tid in admitted]

    all_colony = cold_Cretry + cold_Csingle + hot_Cretry + hot_Csingle

    # ---- cold_failed from the cold SOLO records (never from meta) ----
    cold_failed = [tid for tid in admitted if not t[tid]["cold"]["A"]["success"]]

    # Ceiling route: with no cold failure the parity clause would be vacuously true.
    if not cold_failed:
        gates.append(("H-1 recovery parity", False,
                      "cold solo passed every admitted task — reason question VOID "
                      "(ceiling baseline)"))
        notes.append("INCONCLUSIVE: the cold solo passed every admitted task, so H-1 has "
                     "nothing to test — a ceiling baseline is not evidence and never "
                     "prints PASS")
        return gates, "INCONCLUSIVE", notes

    a_cps = cost_per_solved(cold_A + hot_A_R1)          # solo: cold + hot
    c_cps = cost_per_solved(cold_Cretry + hot_Cretry)   # retry-capable colony: cold + hot
    n_adm = len(admitted)

    # ---- H-1 recovery parity (gating) ----
    a_hot_succ = sum(r["success"] for r in hot_A_R1)
    c_hot_succ = sum(r["success"] for r in hot_Cretry)
    h1a = a_hot_succ >= c_hot_succ
    missed = [tid for tid in cold_failed if not t[tid]["hot"]["A_R1"]["success"]]
    h1b = not missed
    h1 = h1a and h1b
    h1_detail = (f"A-hot-R1 {a_hot_succ}/{n_adm} vs C-hot-retry {c_hot_succ}/{n_adm}; "
                 f"cold-failed (solo) {cold_failed}, "
                 + (f"A-hot-R1 missed {missed}" if missed else "A-hot-R1 solved all of them"))
    gates.append(("H-1 recovery parity", h1, h1_detail))

    # ---- H-2 cheapness (gating) ----
    if a_cps is None:
        h2, h2_detail = False, "A-hot-R1 arm solved 0 task-attempts (cost-per-solved undefined)"
    elif c_cps is None:
        h2, h2_detail = True, f"A ${a_cps:.6f}; C solved 0 (C cost-per-solved undefined/infinite)"
    else:
        h2 = a_cps <= COST_RATIO * c_cps
        h2_detail = (f"A ${a_cps:.6f} vs {COST_RATIO}xC ${COST_RATIO * c_cps:.6f} "
                     f"(A/C = {a_cps / c_cps:.2f}x)")
    gates.append(("H-2 cheapness", h2, h2_detail))

    # ---- H-4 discipline ----
    every = cold_A + cold_Cretry + cold_Csingle + hot_A_R1 + hot_A_R2 + hot_Cretry + hot_Csingle
    cov_min = min(r["reasoning_coverage"] for r in every)
    c_unsup = sum(r["unsupported_completions"] for r in all_colony)
    a_hot_dup = mean([r["duplication"] for r in hot_A_R1])
    a_cold_dup = mean([r["duplication"] for r in cold_A])
    r_cov = next((r for r in every if r["reasoning_coverage"] < 1.0), None)
    gates.append(("H-4a traces", cov_min >= 1.0,
                  f"min reasoning coverage {cov_min:.3f} over all {len(every)} runs "
                  f"(need 1.000)"
                  + (f"; low record: success={r_cov['success']}" if r_cov else "")))
    gates.append(("H-4b unsupported", c_unsup == 0, f"colony total unsupported {c_unsup}"))
    gates.append(("H-4c duplication", a_hot_dup <= a_cold_dup,
                  f"A-hot-R1 {a_hot_dup:.2f} vs A-cold {a_cold_dup:.2f}"))
    h4 = all(passed for gid, passed, _ in gates if gid.startswith("H-4"))

    # ---- H-3 record form (reported, not gating) ----
    r1_succ = sum(r["success"] for r in hot_A_R1)
    r2_succ = sum(r["success"] for r in hot_A_R2)
    r1_cost = sum(r["cost_usd"] for r in hot_A_R1)
    r2_cost = sum(r["cost_usd"] for r in hot_A_R2)
    notes.append(f"H-3 record form (reported): R1 reason-only {r1_succ}/{n_adm} @ ${r1_cost:.6f} "
                 f"vs R2 reason+artifact {r2_succ}/{n_adm} @ ${r2_cost:.6f}")

    # ---- H-5 colony ratio (reported, not gating) ----
    cs_succ = sum(r["success"] for r in hot_Csingle)
    rounds_note = []
    for tid in admitted:
        cr = t[tid].get("colony_rounds") or {}
        rounds_note.append(f"{tid}: retry cold/hot {cr.get('C_retry_cold', '?')}/"
                           f"{cr.get('C_retry_hot', '?')} vs single cold/hot "
                           f"{cr.get('C_single_cold', '?')}/{cr.get('C_single_hot', '?')}")
    retry_ran_two = any(((t[tid].get("colony_rounds") or {}).get("C_retry_hot", 0) or 0) >= 2
                        for tid in admitted)
    notes.append(f"H-5 colony ratio (reported): C-hot-retry {c_hot_succ}/{n_adm} vs "
                 f"C-hot-single {cs_succ}/{n_adm}; rounds [{' | '.join(rounds_note)}]; "
                 f"retry-capable ran >=2 rounds on hot: {retry_ran_two} "
                 f"(pre-registered ratio {RETRY_RATIO} vs control {SINGLE_RATIO})")

    # ---- reported: diversity ----
    notes.append("diversity (reported): A-hot-R1 "
                 f"{mean([r['diversity'] for r in hot_A_R1]):.2f} vs C-hot-retry "
                 f"{mean([r['diversity'] for r in hot_Cretry]):.2f}")

    # ---- kill condition: on every admitted task, A-hot-R1 ~= A-cold (success and cost) ----
    kill_rows, kill_all = [], True
    for tid in admitted:
        ac, ah = t[tid]["cold"]["A"], t[tid]["hot"]["A_R1"]
        same_succ = ac["success"] == ah["success"]
        drift = (abs(ah["cost_usd"] - ac["cost_usd"]) / ac["cost_usd"]
                 if ac["cost_usd"] > 0 else (0.0 if ah["cost_usd"] == 0 else 1.0))
        tripped_here = same_succ and drift < KILL_TOLERANCE
        kill_rows.append(f"{tid} success {ac['success']}=={ah['success']}, cost drift {drift:.1%}")
        kill_all = kill_all and tripped_here
    notes.append(("KILL TRIPPED: the reason moves the solo nothing — " + "; ".join(kill_rows))
                 if kill_all else ("kill clear — " + "; ".join(kill_rows)))

    # ---- refutation: C-hot-retry passes an admitted task A-hot-R1 fails ----
    refuted = [tid for tid in admitted
               if t[tid]["hot"]["C_retry"]["success"] and not t[tid]["hot"]["A_R1"]["success"]]
    if refuted:
        notes.append(f"REFUTED: C-hot-retry recovered task(s) A-hot-R1 failed — {refuted}")

    if kill_all or refuted:
        verdict = "CLOSE"
        notes.append("HYP-012 rejected: recovery is colony-structural (or the reason moves "
                     "the solo nothing)")
    elif h1 and h2 and h4:
        verdict = "GRADUATE"
        notes.append("reason-bearing failure records graduate as the failure-memory form "
                     "(one cheap reader; the artifact alone was measured inert in EXP-010)")
    elif h1 and h2 and not h4:
        verdict = "PARK"
        notes.append("H-1/H-2 hold but H-4 discipline failed — blocked from GRADUATE "
                     "(brief section 4 lists H-4 in the confirmed-iff set)")
    else:
        verdict = "PARK"
        notes.append("inconclusive: reason-bearing memory stays research")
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
    a0_state, _, a0_problems, _adm, _park = a0_status(results)
    if a0_state == "error":
        print("ERROR: A-0 record unreadable or inconsistent")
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
    print(f"SEAL CHECK: INTACT ({'/'.join(freeze_exp011.SNAPSHOTS)} match FREEZE.json)")

    try:
        gates, verdict, notes = evaluate(results)
    except (KeyError, TypeError, ValueError) as e:
        print(f"ERROR: results file unusable {type(e).__name__}: {e} "
              "(see results.template_011.json)")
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
