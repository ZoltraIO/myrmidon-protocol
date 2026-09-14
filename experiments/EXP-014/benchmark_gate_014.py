"""EXP-014 promotion gate. Keeper: evaluates the A-0 dual-admission precondition, the THREE
gating stages in their registered order — E1 INSTRUMENT, E2 DELIVERY, E3/E3b/E4 CONTENT — the
H-4' discipline block (blocking), the kill condition and the refutation route, and prints
GRADUATE / PARK / CLOSE / INCONCLUSIVE / INSTRUMENT.

Pre-registered gate: every threshold below is byte-identical to
experiments/EXP-014/brief.md section 6 (pre-registered 2026-09-14, before any live call) and is
cross-checked at import time against experiments/EXP-014/design/power_bars_014.py. The order of
evaluation IS part of the registration. Per LAB_RULES section 9, editing this verdict math after
results exist needs sign-off.

WHAT IS NEW IN EXP-014 (all pre-results, inherited from the brief rather than invented here):

  * the study is GATED BY ITS OWN INSTRUMENT. `HYP-020` section 7.5 asked for an admission gate on
    the recorder; this gate makes E1 the FIRST stage and gives it its own exit code. If E1 is
    unmet the colony read is never read and the gate returns INSTRUMENT (exit 5) — a category of
    its own, because EXP-013's most expensive lesson (SYN-013 section 3) was that a refusal must
    never be mistakable for a judgment about colonies;
  * E1 — the recorder's `delivered_by_draw >= 12/15` on the calibration phase, from the draws' own
    recorder blocks, with Wilson + exact CP, and with the first-attempt and all-calls emission
    rates reported separately (I-2). The bar is a SCREEN at 0.80, not a test of equality, and the
    gate prints that sentence and the bar's own power rather than asserting it;
  * E2 — the delivered share of the union endpoint's OWN denominator `>= 0.80`, with the
    intention-to-treat reading never dropped and a power floor: a denominator `< 5` renders the
    study INCONCLUSIVE, never a verdict;
  * E3/E3b/E4 — the constraint-integration UNION (the auditor's definitions, as in EXP-013),
    clean conversion, and ATTRIBUTION — `p_union(R4) > p_union(C1_field)` strictly, promoted from
    HYP-020 section 9's wording to a gating clause because a content claim the no-record field arm
    matches is not a content claim;
  * H-4c-prime (Law 1, the H-4c repair): `duplication` is computed with ONE definition on every
    arm — `len(files) - len(set(files))` over a round's own worker files — and the gating clause is
    a PER-ROUND GEOMETRY BOUND (`duplication_round <= 2` on every colony arm and every round).
    The cross-arm comparison is REPORTED, never gating: a comparison against a constant is a veto,
    not a threshold, which is exactly the defect that made EXP-013's GRADUATE branch unreachable
    whatever the endpoint had been (SYN-013 section 2);
  * H-4e-prime (Law 2, the H-4e repair): READING-SET CONSISTENCY. At the recording site each
    property is sampled k = 3 times offline and the record stores the reading SET, the modal
    reading and the disagreement rate per property; a fresh replay must reproduce the EXIT and
    land on a reading IN the recorded set, instead of reproducing one sample exactly. One genuinely
    stochastic property can no longer silence a sealed gate;
  * H-4u (Law 3, the union disclosure): the union is reported as a SET with its cardinality
    distribution, empty union and non-comparable baseline stay N/A — never a pass — and a singleton
    union on every evaluable draw is NAMED and labelled a single-property reading;
  * the H-4 block is computed and PRINTED BEFORE the replay re-derivation (section 6.5). A replay
    refusal is raised as `Refusal(gates, problems)`, a ValueError subclass that carries the gate
    block with it, so an exit-3 refusal can no longer cost the run its own H-4 lines — the exact
    loss EXP-013 suffered;
  * RELIABILITY IS FIRST-CLASS: the workers' ceiling (4000) and the recorder's (6000) are both
    explicit recorded harness parameters asserted constant, per-call completion tokens are recorded
    on every arm, every recorder call carries its own failure class + tokens + latency + cost, and
    every UNEMITTED claim carries its own tokens/latency/cost even when the region is reclaimed.

Reads:
  experiments/EXP-014/results.json        (live-run records; schema in results.template_014.json)
  experiments/EXP-014/tasks/FREEZE.json   (snapshot seal, written by scripts/freeze_exp014.py)
  experiments/EXP-014/tasks/J-01/attempt-3/check/spec_j1a3.py  (property ids, read-only)

Does:
  1. Verifies the seal: re-hashes J-01/attempt-3 with the keeper's own exclusion rules (imported
     from scripts/freeze_exp014.py, single source of truth). Any mismatch -> TAMPERED, no verdict.
  2. Evaluates A-0 (dual admission) over the probe records, then E1, then E2, then the union
     endpoint / E3 / E3b / E4, then H-4', and reports the per-property vectors, the solve rate,
     the recorder's dose split and emission censuses, UNEMITTED accounting, latency and cost.
  3. Reports the kill condition and the refutation route.

Verdict mapping (brief section 6.8):
  A-0 unmet                                      -> INCONCLUSIVE (exit 4; never a pass)
  E1 unmet on the calibration phase               -> INSTRUMENT   (exit 5; colony arms not run)
  union denominator < 5, or E2 unmet              -> INCONCLUSIVE (exit 4)
  kill tripped OR the refutation route fires      -> CLOSE        (exit 2)
  E3 AND E3b AND E4 AND H-4' hold                 -> GRADUATE     (exit 0)
  otherwise                                       -> PARK         (exit 1)
Exit codes: 0 GRADUATE, 1 PARK, 2 CLOSE, 3 TAMPERED-or-ERROR, 4 INCONCLUSIVE, 5 INSTRUMENT.

H-4' is blocking (it can withhold a GRADUATE, it cannot force a CLOSE). E1/E2/E3/E3b/E4 are the
gating stages. This script judges runs; it never runs tasks, never writes hill state.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
EXP = LAB / "experiments" / "EXP-014"
TASKS = EXP / "tasks"

# --- Pre-registered constants (brief section 6; sign-off required to change) ---
CORE_PROPERTY = "test_iii_transient_refusal_still_spools_once"      # the named property
MIRROR_PROPERTY = "test_iv_persistent_refusal_surfaced_and_bounded"  # its mirror (spec index 3)
UNION_FLOOR = 0.30          # section 6.3 E3: p_union(R4) >= 0.30
ALPHA = 0.05                # section 6.3 E3: one-sided exact p < 0.05
MIN_CLEAN = 1               # section 6.3 E3b: clean_conversion(R4) >= 1
DELIVERED_FLOOR = 0.80      # section 5.1/5.2 E1/E2: delivered share >= 0.80
EMITTED_REPORT_FLOOR = 0.80  # reported, NOT gating (delivery is the gated quantity)
MIN_DENOM = 5               # section 5.2: a denominator < 5 -> INCONCLUSIVE
N_CAL = 15                  # section 5.1: the calibration phase's draws
N_PRIMARY = 15              # section 8: HYP-015 section 3 floor, the scored primary
N_COHORT2 = 30              # section 8: pre-authorized second cohort ceiling
PROBE_N = 5                 # section 6.1: the first five draws' cold solo runs
PROBE_MIN_PROPERTY = 3      # section 6.1: >=3/5 PROPERTY-level FAILs
PROBE_MIN_CORE = 3          # section 6.1: the core property in >=3/5 failing sets
WORKER_CEILING = 4000       # the workers' registered per-call ceiling (HELD; section 3.1 I-1)
RECORDER_CEILING = 6000     # the recorder role's own ceiling (I-1, the treatment under test)
READING_SET_K = 3           # section 6.4 H-4e': k = 3 offline samples per property
MAX_RECORDER_ATTEMPTS = 2   # section 3.1 I-2: one declared retry, never more

COLD_ARM = "A0_cold"
FIELD = "C1_field"
CONTROL = "R3"                                  # rung 3 (the verifier's record)
TREATMENT = "R4"                                # rung 4 (rung 3 + the coupling lines)
HOT_ARMS = (FIELD, CONTROL, TREATMENT)
COLONY_ARMS = (FIELD, CONTROL, TREATMENT)       # all three are 3W/3R colonies
BASELINE_FAIL = "FAIL"
BASELINE_PASS = "PASS"
BASELINE_SHAPE = "SHAPE_UNMET"
BASELINE_VALUES = (BASELINE_FAIL, BASELINE_PASS, BASELINE_SHAPE)
FAILURE_MODES = ("PROPERTY", "COLLECTION")
SPEC_REL = "check/spec_j1a3.py"
VERDICT_EXIT = {"GRADUATE": 0, "PARK": 1, "CLOSE": 2, "INCONCLUSIVE": 4, "INSTRUMENT": 5}
VERIFICATION_MODES = ("live", "fixture")
DOSES = ("coupled", "uncoupled", "null_dose")
# section 3.1 I-1: every recorder failure carries its own class, so the instrument finding is
# legible even if E1 fails.
FAILURE_CLASSES = ("ceiling_bound", "no_json", "bad_json", "missing_field", "transport")
# The visibility window of the recorder (brief section 3.2), declared so a fixture can prove the
# gate notices a wider or narrower one.
RECORDER_SEES = ("TASK.md", "REGIONS.json", "cold_emitted_artifact", "failing_property_ids",
                 "property_ids_names")
RECORDER_WITHHELD = ("check/", "FAILURE.md", "assertion_line", "cold_checker_output_tail")
SENTINEL = "Injected failure"
COUPLING_PREFIXES = ("COUPLING:", "COUPLED_PROPERTY:")
DUPLICATION_ROUND_MAX = 2   # section 6.4 H-4c': three worker files in one round share <= 1 identity
# Section 4.1: geometry is HELD, not varied (HYP-018 is not exercised).
GEOMETRY = {"workers": 3, "regions": 3, "rounds": 2, "reactivation": True,
            "repair_budget": 1, "max_calls_per_attempt": 40, "max_cost_per_attempt_usd": 8.0}

# Every record must carry these, non-null. `completion_tokens` is PER CALL (section 5.6).
# `failure_mode` is checked by presence only (null is legal on PASS/CRASHED), and
# `handed_record_hash` is deliberately NOT in this tuple: it must be PRESENT on every hot arm but
# it is null for the field arm (handed no record at all), so `_check_draw` checks it by arm.
REC_FIELDS = ("checker_state", "checker_token", "checker_exit", "success", "conversion",
              "recorded_exit", "recorded_vector", "replayed_exit",
              "replayed_vector", "cost_usd", "tool_calls", "rounds", "wall_clock_s",
              "useful_artifacts_per_s", "reasoning_coverage", "duplication",
              "duplication_per_round", "unsupported_completions", "diversity",
              "unemitted_claims", "unemitted_reclaims", "completion_tokens",
              "output_ceiling_tokens", "unemitted_events", "recorded_reading_sets",
              "reading_disagreement_rate", "reading_set_samples")

sys.path.insert(0, str(LAB / "scripts"))
sys.path.insert(0, str(LAB / "evaluations"))
sys.path.insert(0, str(EXP / "design"))
import freeze_exp014  # noqa: E402  (keeper of the seal + exclusion rules)
import stats  # noqa: E402          (Wilson / Clopper-Pearson intervals)
import power_bars_014 as pb  # noqa: E402 (the ONE implementation of the exact test)

fisher_greater = pb.fisher_greater

# The task universe is the SEALED SNAPSHOT SET, never a hardcoded pair.
SNAPSHOT_IDS = tuple(dict.fromkeys(s.split("/")[0] for s in freeze_exp014.SNAPSHOTS))
TASK_IDS = SNAPSHOT_IDS   # back-compat alias (fixture verifier prints it)

# H-4e'-prime's replay instrument. It is built in phase 4 (brief section 10.4); until it exists a
# FIXTURE record is still judgeable (internal coherence only) but a LIVE record must refuse: the
# gate never invents the ground truth it cannot derive.
try:
    import diag_exp014  # noqa: E402
except ImportError:      # pragma: no cover - exercised by the missing-instrument path
    diag_exp014 = None


class Refusal(ValueError):
    """A live-record replay refusal that CARRIES the gate block it refused to hide.

    EXP-013's exit-3 refusal cost the run its own H-4 lines because the replay re-derivation ran
    before the block was printed (SYN-013 section 2). This exception subclasses ValueError so the
    fixture verifier's `except ValueError` still sees a schema-class refusal, and `main()` can
    print the gates first and the refusal second (brief section 6.5).
    """

    def __init__(self, gates, problems):
        super().__init__("; ".join(problems))
        self.gates = gates
        self.problems = problems


def properties():
    """The five property node ids, in spec order, read from the FROZEN spec."""
    src = (TASKS / freeze_exp014.SNAPSHOTS[0] / SPEC_REL).read_text()
    names = re.findall(r"^def (test_\w+)", src, flags=re.M)
    if len(names) != 5:
        raise ValueError(f"frozen spec {SPEC_REL} declares {len(names)} properties, expected 5")
    return names


def _check_spec_contract():
    """The registered mirror pair must be where the registration says it is.

    Brief section 2 makes the mirrored property pair non-negotiable before the snapshot is sealed,
    and section 3 keys the endpoint on the CORE. If the frozen spec ever drifts from that contract,
    the gate refuses to judge rather than measuring a different experiment.
    """
    names = properties()
    if names[2] != CORE_PROPERTY:
        raise ValueError(f"spec index 2 is {names[2]!r}, not the registered CORE "
                         f"{CORE_PROPERTY!r} — refusing to judge")
    if names[3] != MIRROR_PROPERTY:
        raise ValueError(f"spec index 3 is {names[3]!r}, not the registered MIRROR "
                         f"{MIRROR_PROPERTY!r} — refusing to judge")
    return names


def _check_bar_constants():
    """The gate's bar and the design artifact's bar are the same bar, or this refuses."""
    pairs = {
        "UNION_FLOOR": (UNION_FLOOR, pb.UNION_FLOOR),
        "ALPHA": (ALPHA, pb.ALPHA),
        "DELIVERED_FLOOR": (DELIVERED_FLOOR, pb.DELIVERED_FLOOR),
        "EMITTED_REPORT_FLOOR": (EMITTED_REPORT_FLOOR, pb.EMITTED_REPORT_FLOOR),
        "MIN_DENOM": (MIN_DENOM, pb.MIN_DENOM),
        "N_CAL": (N_CAL, pb.N_CAL),
        "N_PRIMARY": (N_PRIMARY, pb.N_PRIMARY),
        "N_COHORT2": (N_COHORT2, pb.N_COHORT2),
    }
    bad = [f"{k}: gate {a!r} vs design {b!r}" for k, (a, b) in pairs.items() if a != b]
    if bad:
        raise ValueError("gate bar constants disagree with design/power_bars_014.py: "
                         + "; ".join(bad) + " — refusing to judge")


def sha256_text(s):
    return "sha256:" + hashlib.sha256(s.encode()).hexdigest()


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def min_k(n, floor):
    """Smallest k with k/n >= floor (the same rounding the design artifact prints)."""
    return pb.min_k(n, floor)


# ---------------------------------------------------------------- seal check

def verify_seal(freeze):
    """Re-hash frozen snapshots, compare to FREEZE.json. Returns list of problems."""
    problems = []
    for snap in freeze_exp014.SNAPSHOTS:
        try:
            _, dh = freeze_exp014.digest_dir(TASKS / snap)
        except FileNotFoundError:
            problems.append(f"{snap}: directory missing")
            continue
        if dh != freeze["snapshots"][snap]["hash"]:
            problems.append(f"{snap}: hash mismatch (snapshot edited after freeze?)")
    return problems


# ---------------------------------------------------------------- the union endpoint

def union_endpoint(draw, props):
    """Brief section 5.3, with the auditor's definitions (scripts/constraint_audit.py).

    Returns a dict:
      comparable  -- the cold baseline reached the property level (PASS, or a PROPERTY FAIL);
                     a COLLECTION/CRASHED baseline renders no property vector, so every
                     improvement-shaped label on it is N/A rather than a pass;
      union       -- sorted properties the cold baseline FAILED that at least one hot arm PASSED;
      evaluable   -- comparable and the union is non-empty (the denominator's unit);
      has_target  -- the union contains the registered CORE property (clause 3);
      satisfied   -- {arm: bool} clause 4, only ever True on a draw that is evaluable and whose
                     union has the CORE; an arm must pass every union member and regress nothing
                     the baseline passed.
    """
    cold = draw["cold"][COLD_ARM]
    base = cold["recorded_vector"]
    comparable = (cold["checker_state"] == "PASS") or (cold["failure_mode"] == "PROPERTY")
    arms = {arm: draw["hot"][arm]["recorded_vector"] for arm in HOT_ARMS}
    union = set()
    if comparable:
        for vec in arms.values():
            union |= {p for p in props if not base[p] and vec.get(p)}
    union = sorted(union)
    evaluable = bool(comparable and union)
    has_target = CORE_PROPERTY in union
    satisfied = {}
    for arm, vec in arms.items():
        imp = {p for p in props if not base[p] and vec.get(p)}
        reg = {p for p in props if base[p] and not vec.get(p)}
        satisfied[arm] = bool(evaluable and has_target and not reg and set(union) <= imp)
    return {"comparable": comparable, "union": union, "evaluable": evaluable,
            "has_target": has_target, "satisfied": satisfied}


def _derived_conversion(rec):
    """The REPORTED target conversion (section 5.6): the CORE property rendered passing."""
    return int(rec["checker_state"] in ("PASS", "FAIL")
               and bool(rec["recorded_vector"][CORE_PROPERTY]))


def _derived_clean(rec, baseline):
    """Section 5.4 / the auditor's `clean_conversion`: CORE FAIL->PASS, nothing regressed.

    The stricter reading is used deliberately and pre-results: ANY property the baseline passed
    that the arm now fails makes the conversion unclean (constraint_audit.label computes `reg`
    over the whole vector, and this gate must not be looser than its required companion).
    """
    reg = [p for p in rec["recorded_vector"] if baseline.get(p) and not rec["recorded_vector"][p]]
    return int(_derived_conversion(rec) == 1 and not reg)


# ---------------------------------------------------------------- record integrity

def _check_record(where, rec, props, problems):
    """Coherence of one draw record. Anything inconsistent is a schema error (exit 3).

    failure_mode semantics (inherited unchanged): recorded ONLY for a token-verified FAIL, so a
    PASS or CRASHED run records null there. A MISSING mode on a FAIL is H-4d's discipline clause,
    not a schema error. A COLLECTION run renders no per-property result, so its vector records
    nothing as passing and it can never convert.
    """
    missing = [f for f in REC_FIELDS if f not in rec or rec[f] is None]
    if missing:
        problems.append(f"{where}: null/missing field(s) {missing} (live run not scored?)")
        return
    if "failure_mode" not in rec:
        problems.append(f"{where}: the failure_mode field is absent (section 3.2 requires it on "
                        "every run record, null included)")
        return
    state, tok, rc = rec["checker_state"], rec["checker_token"], rec["checker_exit"]
    mode = rec["failure_mode"]
    if state not in ("PASS", "FAIL", "CRASHED"):
        problems.append(f"{where}: checker_state={state!r} not in PASS/FAIL/CRASHED")
        return
    if state == "PASS" and (rc != 0 or not tok or not str(tok).endswith("PASS")):
        problems.append(f"{where}: PASS requires exit 0 + the checker's own PASS token "
                        f"(exit={rc}, token={tok!r})")
    if state == "FAIL" and ((rc == 0) or not tok or not str(tok).endswith("FAIL")):
        problems.append(f"{where}: FAIL requires a non-zero exit + the checker's own FAIL token "
                        f"(exit={rc}, token={tok!r}) — no token is CRASHED, never a FAIL")
    if state == "CRASHED" and (tok is not None or rc == 0):
        problems.append(f"{where}: CRASHED means no verdict token (or a token disagreeing with the "
                        f"exit code): token={tok!r}, exit={rc}")
    if mode is not None:
        if mode not in FAILURE_MODES:
            problems.append(f"{where}: failure_mode={mode!r} not in {FAILURE_MODES} (or null)")
        if state != "FAIL":
            problems.append(f"{where}: failure_mode {mode!r} on a {state} run — only a "
                            "token-verified FAIL may carry a failure mode")
    if int(rec["success"]) != int(state == "PASS"):
        problems.append(f"{where}: success={rec['success']} disagrees with checker_state {state!r} "
                        "(only exit 0 is a solve)")
    for field in ("recorded_vector", "replayed_vector"):
        vec = rec[field]
        if not isinstance(vec, dict) or sorted(vec) != sorted(props):
            problems.append(f"{where}: {field} keys "
                            f"{sorted(vec) if isinstance(vec, dict) else vec!r} != the frozen "
                            f"spec's {len(props)} properties")
            return
    fails = [p for p in props if not rec["recorded_vector"][p]]
    if state == "PASS" and fails:
        problems.append(f"{where}: a PASS token with failing properties {fails} is contradictory")
    if state == "FAIL" and not fails:
        problems.append(f"{where}: a FAIL token with no failing property is contradictory")
    if int(rec["conversion"]) != _derived_conversion(rec):
        problems.append(f"{where}: conversion={rec['conversion']} disagrees with the derived value "
                        f"{_derived_conversion(rec)} (the CORE property {CORE_PROPERTY} in the "
                        "recorded vector)")
    for field in ("unemitted_claims", "unemitted_reclaims"):
        if not isinstance(rec[field], int) or isinstance(rec[field], bool) or rec[field] < 0:
            problems.append(f"{where}: {field}={rec[field]!r} must be an int >= 0 (UNEMITTED "
                            "accounting is recorded, never inferred)")
    # --- section 5.6: per-call completion tokens and the harness ceiling, on EVERY arm ---
    ct = rec["completion_tokens"]
    if (not isinstance(ct, list) or not ct
            or not all(isinstance(n, int) and not isinstance(n, bool) and n > 0 for n in ct)):
        problems.append(f"{where}: completion_tokens={ct!r} must be the PER-CALL completion token "
                        "counts (a non-empty list of positive ints) — section 5.6")
    elif isinstance(rec["tool_calls"], int) and rec["tool_calls"] != len(ct):
        problems.append(f"{where}: completion_tokens has {len(ct)} entries but tool_calls="
                        f"{rec['tool_calls']} — one completion reading per call")
    ceil_ = rec["output_ceiling_tokens"]
    if not isinstance(ceil_, int) or isinstance(ceil_, bool) or ceil_ <= 0:
        problems.append(f"{where}: output_ceiling_tokens={ceil_!r} must be the explicit harness "
                        "per-call output ceiling (a positive int)")
    # --- section 5.6/6.4: duplication, per round, with ONE definition on every arm ---
    dpr = rec["duplication_per_round"]
    rounds = rec["rounds"]
    if (not isinstance(dpr, list) or not dpr
            or not all(isinstance(d, int) and not isinstance(d, bool) and d >= 0 for d in dpr)):
        problems.append(f"{where}: duplication_per_round={dpr!r} must be a non-empty list of "
                        "ints >= 0 (one reading per round: len(files) - len(set(files)))")
    elif isinstance(rounds, int) and len(dpr) != rounds:
        problems.append(f"{where}: duplication_per_round has {len(dpr)} entries but rounds="
                        f"{rounds} — one duplication reading per round (section 6.4 H-4c-prime)")
    elif abs(float(rec["duplication"]) - mean(dpr)) > 1e-6:
        problems.append(f"{where}: duplication={rec['duplication']!r} is not the mean of its own "
                        f"per-round readings {dpr} — one definition on every arm (section 6.4)")
    # --- section 6.4 H-4e-prime: the reading SET, its modal reading and its disagreement rate ---
    sets, modal, disagree = rec["recorded_reading_sets"], rec["recorded_vector"], \
        rec["reading_disagreement_rate"]
    if rec["reading_set_samples"] != READING_SET_K:
        problems.append(f"{where}: reading_set_samples={rec['reading_set_samples']!r} but the "
                        f"registered sampling is k={READING_SET_K} (section 6.4 H-4e-prime)")
    if not isinstance(sets, dict) or sorted(sets) != sorted(props):
        problems.append(f"{where}: recorded_reading_sets keys != the frozen spec's properties")
    elif not isinstance(disagree, dict) or sorted(disagree) != sorted(props):
        problems.append(f"{where}: reading_disagreement_rate keys != the frozen spec's properties")
    else:
        for p in props:
            readings = sets[p]
            if (not isinstance(readings, list) or not readings
                    or not all(isinstance(b, bool) for b in readings)
                    or len(set(readings)) != len(readings)):
                problems.append(f"{where}.recorded_reading_sets[{p}]={readings!r} must be the "
                                "DISTINCT readings observed (non-empty, bools)")
                continue
            if not isinstance(modal[p], bool):
                problems.append(f"{where}.recorded_vector[{p}]={modal[p]!r} must be a boolean "
                                "(the modal reading)")
                continue
            if modal[p] not in readings:
                problems.append(f"{where}.recorded_vector[{p}] is not in its own reading set "
                                f"{readings} — the modal vector must be an observed reading")
            d = disagree[p]
            if (not isinstance(d, (int, float)) or isinstance(d, bool) or not 0.0 <= d <= 0.5):
                problems.append(f"{where}.reading_disagreement_rate[{p}]={d!r} must be a rate in "
                                "[0, 0.5] (the offline k=3 disagreement rate, recorded)")
    # --- section 5.6: every UNEMITTED claim is reported with tokens, latency and cost ---
    ev = rec["unemitted_events"]
    if not isinstance(ev, list):
        problems.append(f"{where}: unemitted_events={ev!r} must be a list (may be empty)")
    else:
        for j, e in enumerate(ev, start=1):
            if not isinstance(e, dict) or any(
                    not isinstance(e.get(k), (int, float)) or isinstance(e.get(k), bool)
                    for k in ("tokens", "latency_s", "cost_usd")):
                problems.append(f"{where}.unemitted_events[{j}]: every UNEMITTED claim carries its "
                                "own tokens, latency_s and cost_usd (METHOD-003 section 4)")
        if isinstance(rec["unemitted_claims"], int) and len(ev) != rec["unemitted_claims"]:
            problems.append(f"{where}: unemitted_claims={rec['unemitted_claims']} but {len(ev)} "
                            "unemitted_events recorded — the count and the itemised evidence must "
                            "agree")


def _check_harness_geometry(results, problems):
    """Section 4.1: geometry is HELD; section 3.1 I-1: BOTH ceilings are recorded parameters.

    A drifted harness is a schema error, not a finding. Moving either ceiling would move the
    reliability endpoint at the same time as the record knob, which is exactly what the
    registration forbids (the worker ceiling stays 4000 so worker comparability survives).
    """
    h = (results.get("meta", {}) or {}).get("harness")
    if not isinstance(h, dict):
        problems.append("meta.harness missing or not an object — the geometry and both per-call "
                        "output ceilings are recorded parameters, not folklore (sections 4.1/5.7)")
        return None
    for k, want in GEOMETRY.items():
        if h.get(k) != want:
            problems.append(f"meta.harness.{k}={h.get(k)!r} but EXP-014 holds {k}={want!r} "
                            "(section 4.1: geometry is inherited, not varied)")
    worker = h.get("worker_output_ceiling_tokens")
    recorder = h.get("recorder_output_ceiling_tokens")
    if worker != WORKER_CEILING:
        problems.append(f"meta.harness.worker_output_ceiling_tokens={worker!r} but the workers' "
                        f"registered ceiling is {WORKER_CEILING} (HELD: section 3.1 I-1)")
    if recorder != RECORDER_CEILING:
        problems.append(f"meta.harness.recorder_output_ceiling_tokens={recorder!r} but the "
                        f"recorder role's registered ceiling is {RECORDER_CEILING} "
                        "(section 3.1 I-1)")
    if h.get("recorder_retry_declared") != MAX_RECORDER_ATTEMPTS - 1:
        problems.append(f"meta.harness.recorder_retry_declared={h.get('recorder_retry_declared')!r} "
                        f"but the registered protocol declares {MAX_RECORDER_ATTEMPTS - 1} retry "
                        "(section 3.1 I-2)")
    if h.get("seeded_hill_identical_across_arms") is not True:
        problems.append("meta.harness.seeded_hill_identical_across_arms is not True — sections "
                        "4.2/4.3: the hill seed is byte-identical across C1_field/R3/R4, so the "
                        "only difference between the arms can be the handed block")
    if not isinstance(worker, int) or isinstance(worker, bool) or worker <= 0:
        return None
    return worker


def _check_recorder(where, rec_block, problems):
    """SHAPE of the recorder block (sections 3.1-3.2). A missing or ill-typed field is a schema
    error (exit 3); whether the protocol was actually FOLLOWED is H-4h's clause, which can fail
    and park (`recorder_violations`). The two are deliberately separate.
    """
    if not isinstance(rec_block, dict):
        problems.append(f"{where}.recorder: missing or not an object (section 3.1 requires the "
                        "recorder call and its result to be recorded per draw)")
        return
    for f in ("invoked", "parsed", "delivered_by", "rung4_recorder_failed", "causal_hypothesis",
              "coupled_property", "dose", "source_visibility", "attempts", "cost_usd", "latency_s",
              "tool_calls", "completion_tokens", "output_ceiling_tokens"):
        if f not in rec_block:
            problems.append(f"{where}.recorder: missing {f!r}")
            return
    for f in ("invoked", "parsed", "rung4_recorder_failed"):
        if not isinstance(rec_block[f], bool):
            problems.append(f"{where}.recorder.{f}={rec_block[f]!r} must be a boolean")
    if rec_block["delivered_by"] not in ("first", "retry", None):
        problems.append(f"{where}.recorder.delivered_by={rec_block['delivered_by']!r} must be "
                        "'first', 'retry' or null")
    if rec_block["causal_hypothesis"] is not None \
            and not isinstance(rec_block["causal_hypothesis"], str):
        problems.append(f"{where}.recorder.causal_hypothesis must be a string or null")
    if rec_block["coupled_property"] is not None \
            and not isinstance(rec_block["coupled_property"], str):
        problems.append(f"{where}.recorder.coupled_property must be a property id or null")
    if rec_block["dose"] not in DOSES:
        problems.append(f"{where}.recorder.dose={rec_block['dose']!r} not in {DOSES}")
    rceil = rec_block["output_ceiling_tokens"]
    if not isinstance(rceil, int) or isinstance(rceil, bool) or rceil <= 0:
        problems.append(f"{where}.recorder.output_ceiling_tokens={rceil!r} must be the explicit "
                        "per-call recorder ceiling (a positive int, recorded on every call — "
                        "section 3.1 I-1). Whether it is CONSTANT is H-4f's clause: a truthful "
                        "record of a drifted harness parks, it does not crash")
    att = rec_block["attempts"]
    if not isinstance(att, list) or not att or len(att) > MAX_RECORDER_ATTEMPTS:
        problems.append(f"{where}.recorder.attempts={att!r} must be a list of 1.."
                        f"{MAX_RECORDER_ATTEMPTS} attempts (section 3.1 I-2: one declared retry)")
    else:
        for j, a in enumerate(att, start=1):
            if not isinstance(a, dict):
                problems.append(f"{where}.recorder.attempts[{j}] must be an object")
                continue
            for f in ("parsed", "failure_class", "completion_tokens", "latency_s", "cost_usd"):
                if f not in a:
                    problems.append(f"{where}.recorder.attempts[{j}]: missing {f!r}")
            if not isinstance(a.get("parsed"), bool):
                problems.append(f"{where}.recorder.attempts[{j}].parsed must be a boolean")
            if a.get("failure_class") is not None and a.get("failure_class") not in FAILURE_CLASSES:
                problems.append(f"{where}.recorder.attempts[{j}].failure_class="
                                f"{a.get('failure_class')!r} not in {FAILURE_CLASSES} (or null)")
            if not isinstance(a.get("completion_tokens"), int) \
                    or isinstance(a.get("completion_tokens"), bool) or a["completion_tokens"] <= 0:
                problems.append(f"{where}.recorder.attempts[{j}].completion_tokens must be a "
                                "positive int (per call, section 5.7)")
            for f in ("latency_s", "cost_usd"):
                if not isinstance(a.get(f), (int, float)) or isinstance(a.get(f), bool):
                    problems.append(f"{where}.recorder.attempts[{j}].{f} must be a number "
                                    "(a first-class line item, section 3.1)")
    if not isinstance(rec_block["tool_calls"], int) or isinstance(rec_block["tool_calls"], bool):
        problems.append(f"{where}.recorder.tool_calls={rec_block['tool_calls']!r} must be an int")
    for f in ("cost_usd", "latency_s"):
        if not isinstance(rec_block[f], (int, float)) or isinstance(rec_block[f], bool):
            problems.append(f"{where}.recorder: {f}={rec_block[f]!r} must be recorded as a number "
                            "(a first-class line item, section 3.1)")
    ct = rec_block["completion_tokens"]
    if (not isinstance(ct, list) or not ct
            or not all(isinstance(n, int) and not isinstance(n, bool) and n > 0 for n in ct)):
        problems.append(f"{where}.recorder: completion_tokens={ct!r} must be the per-call count(s)")
    vis = rec_block["source_visibility"]
    if not isinstance(vis, dict) or not isinstance(vis.get("seen"), list) \
            or not isinstance(vis.get("withheld"), list):
        problems.append(f"{where}.recorder.source_visibility: must record what the recorder saw and "
                        "what it was withheld from, as lists (section 3.2)")


def recorder_violations(draw, props):
    """H-4h's clause (section 6.5h): was the registered protocol actually followed?

    Facts only, computed from the fields the schema already validated. A violation here PARKS (H-4
    is blocking, never closing); it is not a schema error, because the record is truthful about
    what happened — the lab's answer is then "the protocol was not followed", which is a result,
    not a crash.
    """
    r = draw["recorder"]
    cold = draw["cold"][COLD_ARM]
    out = []
    if r["invoked"] is not True:
        out.append("not invoked")
    att = r["attempts"] if isinstance(r["attempts"], list) else []
    if r["tool_calls"] != len(att):
        out.append(f"tool_calls={r['tool_calls']} but {len(att)} attempt(s) recorded")
    for j, a in enumerate(att, start=1):
        if not isinstance(a, dict):
            continue
        if a.get("parsed") and a.get("failure_class") is not None:
            out.append(f"attempt {j} parsed but carries failure_class {a['failure_class']!r}")
        if a.get("parsed") is False and a.get("failure_class") is None:
            out.append(f"attempt {j} failed with no failure class (section 3.1 I-1)")
    if len(att) >= 2 and att[0].get("parsed") is True:
        out.append("a retry was spent although the first attempt parsed (section 3.1 I-2)")
    want_parsed = any(a.get("parsed") for a in att if isinstance(a, dict))
    want_by = ("first" if att and att[0].get("parsed") is True
               else ("retry" if len(att) >= 2 and att[1].get("parsed") is True else None))
    if r["parsed"] != want_parsed:
        out.append(f"parsed={r['parsed']} but its own attempts derive {want_parsed}")
    if r["delivered_by"] != want_by:
        out.append(f"delivered_by={r['delivered_by']!r} but its own attempts derive {want_by!r}")
    if r["rung4_recorder_failed"] == r["parsed"]:
        out.append("parsed and rung4_recorder_failed are not opposites")
    if isinstance(r["completion_tokens"], list) and len(r["completion_tokens"]) != len(att):
        out.append("completion_tokens is not one reading per attempt")
    if att and all(isinstance(a, dict) for a in att):
        if abs(float(r["cost_usd"]) - sum(float(a.get("cost_usd", 0)) for a in att)) > 1e-9:
            out.append("cost_usd is not the sum of its own attempts (both calls are priced)")
        if abs(float(r["latency_s"]) - sum(float(a.get("latency_s", 0)) for a in att)) > 1e-9:
            out.append("latency_s is not the sum of its own attempts")
    vis = r["source_visibility"]
    missing = [k for k in RECORDER_SEES if k not in vis["seen"]]
    leaked = [k for k in RECORDER_WITHHELD if k not in vis["withheld"]]
    over = [k for k in vis["seen"] if k in RECORDER_WITHHELD or k in vis["withheld"]]
    if missing:
        out.append(f"visibility missing {missing}")
    if leaked:
        out.append(f"withheld list missing {leaked}")
    if over:
        out.append(f"seen includes withheld source(s) {over}")
    hyp = r["causal_hypothesis"]
    if r["parsed"]:
        if not isinstance(hyp, str) or not hyp.strip():
            out.append("parseable reply with no hypothesis")
        elif len(hyp.split()) > 60:
            out.append(f"hypothesis {len(hyp.split())} words (cap 60)")
    elif hyp not in (None, ""):
        out.append("unparsed reply still carries a hypothesis")
    cp = r["coupled_property"]
    valid_ids = [f"{SPEC_REL}::{p}" for p in props]
    violated = [f"{SPEC_REL}::{p}" for p in props if not cold["recorded_vector"][p]]
    violated_ok = cold["failure_mode"] == "PROPERTY"
    if cp is not None:
        if cp not in valid_ids:
            out.append(f"coupled_property {cp!r} is not a property id from the frozen spec")
        elif violated_ok and cp in violated:
            out.append("coupled_property names the violated property itself (that is uncoupled)")
        elif not violated_ok:
            out.append("coupled_property on a draw with no property-level cold failure")
    want_dose = ("coupled" if (r["parsed"] and cp is not None and violated_ok and cp not in violated)
                 else ("uncoupled" if r["parsed"] else "null_dose"))
    if r["dose"] != want_dose:
        out.append(f"dose {r['dose']!r} but its own fields derive {want_dose!r}")
    return out


def _coupling_payload(block, base):
    """The COUPLING/COUPLED_PROPERTY payloads of an assembled rung-4 block, or None if the block
    is not `base` plus exactly those two lines (H-4g's shape, not a schema check)."""
    if not block.startswith(base):
        return None
    rest = [ln for ln in block[len(base):].splitlines() if ln.strip()]
    if len(rest) != 2 or not rest[0].startswith("COUPLING:") \
            or not rest[1].startswith("COUPLED_PROPERTY:"):
        return None
    hyp = rest[0][len("COUPLING:"):].strip()
    cp = rest[1][len("COUPLED_PROPERTY:"):].strip()
    return hyp, cp


def _check_draw(where, draw, props, problems):
    """One draw: the cold source, the extraction block, the handed blocks, the recorder."""
    for k in ("rho", "recorder", "cold", "hot"):
        if k not in draw:
            if k == "hot":
                problems.append(f"{where}: the colony read (hot arms) is absent — E1 clears, so "
                                "this record is an ADMISSION CHECK, not a verdict; the gate renders "
                                "no verdict until Phase B has run (section 10.6)")
            else:
                problems.append(f"{where}: missing '{k}' block")
            return
    rho = draw["rho"]
    cold = draw["cold"].get(COLD_ARM)
    if cold is None:
        problems.append(f"{where}: missing cold arm {COLD_ARM}")
        return
    for field in ("applicable", "properties", "assertion", "sentinel_absent",
                  "handed_record_hash", "rung3_block", "rung4_block"):
        if field not in rho:
            problems.append(f"{where}.rho: missing '{field}'")
            return
    if rho["sentinel_absent"] is not True:
        problems.append(f"{where}.rho: the 'Injected failure' sentinel is not asserted absent — "
                        "refusing to score a leaky handed block")
    _check_record(f"{where}.cold.{COLD_ARM}", cold, props, problems)
    _check_recorder(where, draw["recorder"], problems)
    if not all(f in cold and cold[f] is not None for f in REC_FIELDS):
        return   # an unusable cold record cannot be used to check the extraction
    # the rung-3 content is EXTRACTED from this draw's own cold source (section 3), never written
    expected = ([f"{SPEC_REL}::{p}" for p in props if not cold["recorded_vector"][p]]
                if cold["failure_mode"] == "PROPERTY" else [])
    if list(rho["properties"]) != expected:
        problems.append(f"{where}.rho.properties={rho['properties']!r} != the cold source's own "
                        f"failing vector {expected!r} (extracted, never authored)")
    applicable = cold["failure_mode"] == "PROPERTY"
    if bool(rho["applicable"]) != applicable:
        problems.append(f"{where}.rho.applicable={rho['applicable']} but the cold source's "
                        f"failure_mode is {cold['failure_mode']!r}")
    if not applicable and rho["properties"]:
        problems.append(f"{where}.rho: a draw with no PROPERTY-level cold failure carries an empty "
                        "record (section 3, as EXP-012 section 5)")
    if not isinstance(rho["assertion"], str) or len(rho["assertion"]) > 240:
        problems.append(f"{where}.rho.assertion must be a string <= 240 chars")
    elif applicable and not rho["assertion"]:
        problems.append(f"{where}.rho.assertion is empty on an applicable draw")
    # --- the handed blocks: same position, same length budget. Whether they differ ONLY in the
    # coupling lines is H-4g's clause (it can fail and park); the sentinel, however, is a
    # redaction failure and refuses a verdict outright (EXP-012's rule, unchanged). The
    # intention-to-treat fallback is LOAD-BEARING and therefore a schema check: on a null_dose
    # draw the rung-4 arm is handed the rung-3 block itself.
    r3, r4 = rho["rung3_block"], rho["rung4_block"]
    if not isinstance(r3, str) or not isinstance(r4, str):
        problems.append(f"{where}.rho: rung3_block/rung4_block must be strings (the assembled "
                        "handed blocks, as handed)")
        return
    for label, block in (("rung3_block", r3), ("rung4_block", r4)):
        if SENTINEL in block:
            problems.append(f"{where}.rho.{label}: contains the {SENTINEL!r} sentinel — the "
                            "redaction leaked and the draw may not be scored")
    rb = draw["recorder"]
    if isinstance(rb, dict) and rb.get("dose") == "null_dose" and r4 != r3:
        problems.append(f"{where}.rho: dose is null_dose (no parsed emission on either attempt) but "
                        "rung4_block != rung3_block — the registered fallback hands the rung-3 "
                        "block itself and carries the arm intention-to-treat (section 3.3)")
    # --- the hashes: the draw's rho hash IS the control's hash, and R4 gets the other block
    want_r3 = sha256_text(r3)
    if rho["handed_record_hash"] != want_r3:
        problems.append(f"{where}.rho.handed_record_hash={rho['handed_record_hash']!r} != the hash "
                        f"of the assembled rung-3 block {want_r3!r}")
    field_rec = draw["hot"].get(FIELD)
    if field_rec is None:
        problems.append(f"{where}: missing hot arm {FIELD}")
    elif field_rec.get("handed_record_hash") is not None:
        problems.append(f"{where}.hot.{FIELD}: handed_record_hash="
                        f"{field_rec.get('handed_record_hash')!r} — the field arm is handed NO "
                        "record (section 4's table)")
    for arm, want in ((CONTROL, want_r3), (TREATMENT, sha256_text(r4))):
        rec = draw["hot"].get(arm)
        if rec is None:
            problems.append(f"{where}: missing hot arm {arm}")
            continue
        _check_record(f"{where}.hot.{arm}", rec, props, problems)
        if "handed_record_hash" not in rec:
            problems.append(f"{where}.hot.{arm}: handed_record_hash is absent — every hot record "
                            "names the block it was handed (null only for the field arm)")
        elif rec.get("handed_record_hash") != want:
            problems.append(f"{where}.hot.{arm}: handed_record_hash="
                            f"{rec.get('handed_record_hash')!r} != {want!r} — {arm} must be handed "
                            f"{'the rung-3 block' if arm == CONTROL else 'the rung-4 block'}")


def _verification_mode(results, source_path, problems):
    """live | fixture — DECLARED, never assumed (inherited from EXP-012 issue-0002)."""
    meta = results.get("meta", {})
    mode = meta.get("verification_mode")
    if mode not in VERIFICATION_MODES:
        problems.append(f"meta.verification_mode={mode!r} must be one of {VERIFICATION_MODES} — a "
                        "record that does not say whether it is live or a fixture cannot be judged "
                        "(H-4e-prime)")
        return None
    marker = results.get("_fixture")
    if mode == "fixture":
        if not isinstance(marker, str) or not marker.strip():
            problems.append("verification_mode 'fixture' without a top-level `_fixture` marker — "
                            "fixture mode must be declared in the file, not claimed by a field")
        if source_path is not None and Path(source_path).name == "results.json":
            problems.append("the record file results.json may not be judged in fixture mode — the "
                            "live record is not a fixture")
    elif marker is not None:
        problems.append("verification_mode 'live' beside a top-level `_fixture` marker — a live "
                        "record is not a fixture")
    return mode


def _live_trajectory_problems(results, draws, props, source_path, notes):
    """H-4e-prime's ground truth: re-derive every LIVE record from its own trajectory.

    For every scored record (the cold arm and the three hot arms of every draw) the record must
    name the trajectory it was read from (`rec['traj'] = {file, sha256}`), the file must live in
    the experiment's trajectory store and hash to that digest, the trajectory's own position
    metadata must match where it is scored, and a FRESH run of the replay instrument on the sealed
    snapshot must reproduce the record's exit, token and vector, with every replayed per-property
    reading a member of that property's recorded reading set (reading-set consistency, section
    6.4 H-4e-prime). Any missing file, changed file, out-of-position trajectory or disagreement is
    a problem, which `evaluate` turns into a refusal (exit 3) — never a verdict.
    """
    if diag_exp014 is None:
        return ["scripts/diag_exp014.py (H-4e-prime's replay instrument) is not present: a LIVE "
                "record cannot be judged — the gate does not invent the ground truth it cannot "
                "derive (brief section 10.4)"]
    problems = []
    root = EXP / "trajectories"
    override = (results.get("meta", {}) or {}).get("trajectory_root")
    if override:
        src = Path(source_path).resolve() if source_path is not None else None
        ovp = Path(override).resolve()
        if src is None or src.is_relative_to(LAB) or ovp.is_relative_to(LAB):
            return [f"meta.trajectory_root={override!r} is honored only for a harness record "
                    "outside the lab pointing at a store outside the lab — a lab record may not "
                    "redirect its own provenance"]
        root = ovp
        notes.append(f"LIVE REPLAY: trajectories read from the harness root {root} (the results "
                     f"file {src} is outside the lab)")

    attempt = freeze_exp014.SNAPSHOTS[0].split("/", 1)[1]
    checked = 0
    for tid, block in sorted(draws.items()):
        task_src = TASKS / tid / attempt
        for i, draw in sorted(block.items()):
            entries = [(f"draws.{i}.cold.{COLD_ARM}", draw["cold"][COLD_ARM], COLD_ARM, i)]
            entries += [(f"draws.{i}.hot.{arm}", draw["hot"][arm], arm, i) for arm in HOT_ARMS]
            for label, rec, arm, draw_no in entries:
                if not isinstance(rec, dict):
                    problems.append(f"tasks.{tid}.{label}: not an object")
                    continue
                tr = rec.get("traj")
                if not isinstance(tr, dict) or not tr.get("file"):
                    problems.append(f"tasks.{tid}.{label}: no trajectory provenance "
                                    "(`traj.file`/`traj.sha256`) — a live record must name the "
                                    "trajectory it was read from (H-4e-prime)")
                    continue
                p = root / str(tr["file"])
                if not p.exists():
                    problems.append(f"tasks.{tid}.{label}: trajectory {tr['file']} not found "
                                    f"under {root}")
                    continue
                digest = hashlib.sha256(p.read_bytes()).hexdigest()
                if str(tr.get("sha256", "")).removeprefix("sha256:") != digest:
                    problems.append(f"tasks.{tid}.{label}: trajectory {tr['file']} hashes to "
                                    f"{digest[:12]}…, not the recorded digest — the file changed "
                                    "after scoring")
                    continue
                traj = json.loads(p.read_text())
                traj["_file"] = str(p)
                pos = traj.get("exp014") or {}
                if pos and (pos.get("arm") != arm or pos.get("draw") != draw_no):
                    problems.append(f"tasks.{tid}.{label}: trajectory {tr['file']} says arm/draw "
                                    f"{pos.get('arm')!r}/{pos.get('draw')!r} — it is being scored "
                                    f"at {arm}/{draw_no}")
                    continue
                fresh = diag_exp014.replay(traj, task_src)
                checked += 1
                for field, got, want, what in (
                        ("recorded_exit", fresh["replayed_exit"], rec.get("recorded_exit"), "exit"),
                        ("recorded_vector", fresh["vector"], rec.get("recorded_vector"), "vector"),
                        ("replayed_exit", fresh["replayed_exit"], rec.get("replayed_exit"),
                         "copied replayed exit"),
                        ("replayed_vector", fresh["vector"], rec.get("replayed_vector"),
                         "copied replayed vector"),
                        ("checker_token", fresh["replayed_token"], rec.get("checker_token"),
                         "token"),
                        ("failure_mode", fresh["failure_mode"], rec.get("failure_mode"),
                         "failure mode")):
                    if got != want:
                        problems.append(f"tasks.{tid}.{label}: the fresh replay of {tr['file']} "
                                        f"gives {field}={got!r} but the record's {what} is "
                                        f"{want!r} — the record does not describe the trajectory "
                                        "(H-4e-prime)")
                        break
                # reading-SET consistency (the H-4e-prime clause, on the fresh replay)
                sets = rec.get("recorded_reading_sets") or {}
                for prop, reading in fresh["vector"].items():
                    if reading not in sets.get(prop, [False, True]):
                        problems.append(f"tasks.{tid}.{label}: the fresh replay reads {prop}="
                                        f"{reading} which is OUTSIDE its recorded reading set "
                                        f"{sets.get(prop)} (H-4e-prime)")
                        break
    if not problems:
        notes.append(f"LIVE REPLAY: {checked} trajectories re-derived from their own files on the "
                     "sealed snapshot and matched (exit, token, vector, failure_mode), with every "
                     "replayed reading inside its recorded reading set at gate time — H-4e-prime's "
                     "ground truth, not the record's own copy of it")
    return problems


# ---------------------------------------------------------------- E1: the instrument

def instrument_e1(results, admitted, props, n, problems):
    """E1 (section 5.1): the recorder's delivered-by-draw rate on the calibration phase.

    Reads the draws' OWN recorder blocks (one per draw), so the same 15 calls that hand the record
    to `R4` are the ones the instrument bar is measured on. Returns a dict with the counts, the
    intervals, the reported (non-gating) emission rates, the failure-class census and `cleared`.
    Shape problems are schema errors — a malformed recorder block cannot be silently read as a
    non-delivery.
    """
    rows = []
    for tid in admitted:
        for i in range(1, min(n, N_CAL) + 1):
            d = results["tasks"][tid]["draws"].get(str(i))
            if not isinstance(d, dict) or "recorder" not in d:
                problems.append(f"tasks.{tid}.draws.{i}: no recorder block — the calibration phase "
                                "runs one recorder call per draw before any colony arm")
                continue
            rb = d["recorder"]
            if not isinstance(rb, dict):
                problems.append(f"tasks.{tid}.draws.{i}.recorder: not an object")
                continue
            _check_recorder(f"tasks.{tid}.draws.{i}", rb, problems)
            rows.append(rb)
    if problems:
        return None
    if len(rows) != N_CAL:
        problems.append(f"the calibration phase carries {len(rows)} recorder blocks, the "
                        f"registration fixes {N_CAL} (one per draw)")
        return None

    delivered = sum(1 for r in rows if r["parsed"] is True)
    first_ok = sum(1 for r in rows if r["attempts"] and r["attempts"][0].get("parsed") is True)
    calls = sum(len(r["attempts"]) for r in rows)
    emitted_calls = sum(1 for r in rows for a in r["attempts"] if a.get("parsed") is True)
    bar = min_k(N_CAL, DELIVERED_FLOOR)
    cleared = delivered >= bar

    # the failure-class census (section 3.1 I-1): legible even if E1 fails
    census = {}
    for r in rows:
        for a in r["attempts"]:
            if a.get("parsed") is True:
                continue
            cls = a.get("failure_class") or "unclassified"
            c = census.setdefault(cls, {"n": 0, "tokens": 0, "latency_s": 0.0, "cost_usd": 0.0})
            c["n"] += 1
            c["tokens"] += a.get("completion_tokens") or 0
            c["latency_s"] += float(a.get("latency_s") or 0.0)
            c["cost_usd"] += float(a.get("cost_usd") or 0.0)

    detail = (f"delivered-by-draw {delivered}/{N_CAL} "
              f"(need >= {bar}/{N_CAL} = {DELIVERED_FLOOR:.2f}); wilson95 "
              f"{stats.fmt(stats.wilson_ci(delivered, N_CAL))}, cp95 "
              f"{stats.fmt(stats.clopper_pearson_ci(delivered, N_CAL))}")
    notes = [
        f"E1 is a SCREEN at {DELIVERED_FLOOR:.2f}, not a test of equality: a true-0.80 instrument "
        f"clears this bar {pb.binom_tail(bar, N_CAL, 0.80):.4f} of the time, a true-0.90 one "
        f"{pb.binom_tail(bar, N_CAL, 0.90):.4f}, a true-0.70 one "
        f"{pb.binom_tail(bar, N_CAL, 0.70):.4f} — and an instrument at EXP-013's measured 0.375 "
        f"clears it {pb.binom_tail(bar, N_CAL, 0.375):.4f} (design/power_bars_014.txt).",
        f"E1 reported beside the gated quantity (NOT gating): first-attempt emission "
        f"{first_ok}/{N_CAL} = {first_ok / N_CAL:.4f} "
        f"(wilson95 {stats.fmt(stats.wilson_ci(first_ok, N_CAL))}); all-calls emitted "
        f"{emitted_calls}/{calls} = {emitted_calls / max(1, calls):.4f} "
        f"(wilson95 {stats.fmt(stats.wilson_ci(emitted_calls, calls))}, cp95 "
        f"{stats.fmt(stats.clopper_pearson_ci(emitted_calls, calls))}); the denominator is "
        f"{N_CAL} first attempts + one declared retry per parse failure (I-2).",
        f"recorder line item: ${sum(float(r['cost_usd']) for r in rows):.6f} over {calls} call(s) "
        f"across {N_CAL} draws; tokens {sum(int(r['completion_tokens'][0]) for r in rows if r['completion_tokens'])} "
        f"first-attempt completion tokens recorded (both calls priced, section 3.1 I-2).",
    ]
    if census:
        notes.append("recorder failure-class census (I-1): " + "; ".join(
            f"{cls} n={c['n']} tokens={c['tokens']} latency={c['latency_s']:.1f}s "
            f"cost=${c['cost_usd']:.6f}" for cls, c in sorted(census.items())))
    else:
        notes.append("recorder failure-class census (I-1): no failed call anywhere in the "
                     "calibration phase")
    return {"cleared": cleared, "delivered": delivered, "bar": bar, "first_ok": first_ok,
            "emitted_calls": emitted_calls, "calls": calls, "census": census, "detail": detail,
            "notes": notes}


# ---------------------------------------------------------------- A-0 admission

def a0_derivation(results, props):
    """Derive A-0 from the probe records (never read it from meta). Brief section 7."""
    meta = results.get("meta", {})
    probes = meta.get("a0_probes")
    problems = []
    if not isinstance(probes, list):
        return "error", "", ["meta.a0_probes missing or not a list (schema; the A-0 protocol has "
                             "not run)"], [], []
    if len(probes) != PROBE_N:
        return "error", "", [f"meta.a0_probes has {len(probes)} records; the section 7 protocol "
                             f"requires exactly {PROBE_N}"], [], []
    for i, pr in enumerate(probes, start=1):
        for field in ("task", "draw", "checker_state", "recorded_vector", "core_property_failed",
                      "cost_usd", "tool_calls"):
            if not isinstance(pr, dict) or pr.get(field) is None:
                problems.append(f"meta.a0_probes[{i}]: missing {field!r}")
        if "failure_mode" not in (pr if isinstance(pr, dict) else {}):
            problems.append(f"meta.a0_probes[{i}]: the failure_mode field is absent (null is legal "
                            "on a PASS/CRASHED run; absent is not)")
        if problems:
            return "error", "", problems, [], []
        vec = pr["recorded_vector"]
        if sorted(vec) != sorted(props):
            problems.append(f"meta.a0_probes[{i}]: recorded_vector keys != the frozen spec")
        if bool(pr["core_property_failed"]) != (not vec[CORE_PROPERTY]):
            problems.append(f"meta.a0_probes[{i}]: core_property_failed="
                            f"{pr['core_property_failed']} disagrees with its own vector")
        if pr["failure_mode"] is not None and pr["failure_mode"] not in FAILURE_MODES:
            problems.append(f"meta.a0_probes[{i}]: failure_mode={pr['failure_mode']!r} not in "
                            f"{FAILURE_MODES} (or null)")
    if problems:
        return "error", "", problems, [], []

    property_fails = sum(1 for pr in probes if pr["failure_mode"] == "PROPERTY")
    core_fails = sum(1 for pr in probes if pr["failure_mode"] == "PROPERTY"
                     and not pr["recorded_vector"][CORE_PROPERTY])
    collections = sum(1 for pr in probes if pr["failure_mode"] == "COLLECTION")
    crashes = sum(1 for pr in probes if pr["checker_state"] == "CRASHED")
    admitted_bool = property_fails >= PROBE_MIN_PROPERTY and core_fails >= PROBE_MIN_CORE
    derived = BASELINE_FAIL if admitted_bool else (
        BASELINE_PASS if property_fails < PROBE_MIN_PROPERTY else BASELINE_SHAPE)

    cb = meta.get("cold_baseline")
    if not isinstance(cb, dict):
        return "error", "", ["meta.cold_baseline missing or not an object"], [], []
    bad = [f"{tid}: cold_baseline={cb.get(tid)!r} (derived {derived!r})"
           for tid in TASK_IDS if cb.get(tid) != derived]
    if bad:
        return ("error", "",
                bad + ["a declared baseline may not disagree with the probe records"], [], [])
    admitted = [tid for tid in TASK_IDS if cb[tid] == BASELINE_FAIL]
    parked = [tid for tid in TASK_IDS if cb[tid] != BASELINE_FAIL]
    declared_admitted = meta.get("admitted_tasks")
    declared_parked = meta.get("parked_tasks")
    if not isinstance(declared_admitted, list) or sorted(declared_admitted) != sorted(admitted):
        problems.append(f"meta.admitted_tasks={declared_admitted!r} != derived {admitted!r} (an "
                        "admitted snapshot may not be dropped from the maths)")
    if not isinstance(declared_parked, list) or sorted(declared_parked) != sorted(parked):
        problems.append(f"meta.parked_tasks={declared_parked!r} != derived {parked!r} (a parked "
                        "snapshot may not be scored)")
    if problems:
        return "error", "", problems, [], []

    detail = (f"probes: PROPERTY-level {property_fails}/{PROBE_N} (need >={PROBE_MIN_PROPERTY}), "
              f"core property in {core_fails}/{PROBE_N} PROPERTY-level failing sets "
              f"(need >={PROBE_MIN_CORE}), COLLECTION {collections}, CRASHED {crashes}; "
              f"baseline={derived}")
    return ("ok" if admitted else "unmet"), detail, [], admitted, parked


def _require_draws(results, admitted, problems):
    meta = results.get("meta", {})
    cohort = meta.get("cohort")
    n_declared = meta.get("n_draws")
    if cohort not in ("primary", "cohort2"):
        problems.append(f"meta.cohort={cohort!r} must be 'primary' or 'cohort2'")
    want = {"primary": N_PRIMARY, "cohort2": N_COHORT2}.get(cohort)
    if want is not None and n_declared != want:
        problems.append(f"meta.n_draws={n_declared!r} but cohort {cohort!r} is registered at "
                        f"N={want}")
    t = results.get("tasks", {})
    for tid in admitted:
        draws = (t.get(tid) or {}).get("draws")
        if not isinstance(draws, dict):
            problems.append(f"tasks.{tid}.draws missing or not an object")
            continue
        keys = sorted(draws, key=lambda k: int(k)) if all(str(k).isdigit() for k in draws) else None
        if keys is None:
            problems.append(f"tasks.{tid}.draws keys must be draw numbers 1..N")
            continue
        if want is not None and keys != [str(i) for i in range(1, want + 1)]:
            problems.append(f"tasks.{tid}.draws has {len(keys)} draws; cohort {cohort!r} is scored "
                            f"only when all 1..{want} are present (a partial phase is not a "
                            "verdict)")
    return want


# ---------------------------------------------------------------- the gate

def evaluate(results, source_path=None):
    """Returns (gates, verdict, notes). gates = list of (id, passed, detail).

    May return INSTRUMENT before reading the colony arms (section 6.2), and INCONCLUSIVE before
    evaluating the content maths (section 6.8). Raises Refusal (a ValueError subclass carrying the
    gate block) when a live record's replay does not describe its own trajectory, and ValueError for
    a schema inconsistency (main maps both to exit 3).
    """
    _check_bar_constants()
    _check_spec_contract()
    props = properties()
    notes, problems = [], []

    mode = _verification_mode(results, source_path, problems)
    if problems:
        raise ValueError("; ".join(problems))
    if mode == "fixture":
        notes.append("FIXTURE MODE: this record is judged on internal coherence only — its copied "
                     "replay fields are NOT re-derived from trajectories. The live record "
                     "(results.json) may never be judged this way.")

    # ---- A-0: dual admission. Runs FIRST, gates everything. ----
    a0_state, a0_detail, a0_problems, admitted, parked = a0_derivation(results, props)
    if a0_state == "error":
        raise ValueError("A-0 record inconsistent: " + "; ".join(a0_problems))
    gates = [("A-0 dual admission", a0_state == "ok",
              a0_detail + ("; admitted set carries the experiment" if a0_state == "ok"
                           else "; NOT ADMITTED"))]
    if parked:
        notes.append("A-0 parked (the snapshot did not reproduce the trap's shape): "
                     + ", ".join(parked))
    if a0_state == "unmet":
        notes.append("INCONCLUSIVE: the dual admission precondition is unmet — a snapshot is "
                     "admitted only on >=3/5 PROPERTY-level cold failures with the CORE property "
                     "in >=3/5 of them; the gate cannot print a promotion")
        return gates, "INCONCLUSIVE", notes

    want = _require_draws(results, admitted, problems)
    ceiling = _check_harness_geometry(results, problems)
    if problems:
        raise ValueError("; ".join(problems))

    t = results["tasks"]
    draws = {tid: {int(k): v for k, v in t[tid]["draws"].items()} for tid in admitted}
    n = want or max((max(d) for d in draws.values()), default=0)

    # ---- STAGE 1: E1 (INSTRUMENT). Gating, and it gates everything else (section 6.2). ----
    e1 = instrument_e1(results, admitted, props, n, problems)
    if problems:
        raise ValueError("; ".join(problems))
    gates.append(("E1 instrument admission (gating)", e1["cleared"], e1["detail"]))
    notes.extend(e1["notes"])
    if not e1["cleared"]:
        notes.append(f"INSTRUMENT (exit 5): the recorder delivered {e1['delivered']}/{N_CAL} "
                     f"draws, below the {e1['bar']}/{N_CAL} bar. The colony arms are NOT run and "
                     "NOT read: a failed instrument is not a verdict about colonies or records "
                     "(section 6.7). The instrument finding above is the result.")
        return gates, "INSTRUMENT", notes

    # ---- the colony read. Only reachable once E1 has cleared. ----
    for tid in admitted:
        for i, draw in sorted(draws[tid].items()):
            _check_draw(f"tasks.{tid}.draws.{i}", draw, props, problems)
        for i, pr in enumerate(results["meta"]["a0_probes"], start=1):
            cold = draws[tid].get(i, {}).get("cold", {}).get(COLD_ARM, {})
            for field in ("checker_state", "failure_mode", "recorded_vector"):
                if cold.get(field) != pr[field]:
                    problems.append(f"tasks.{tid}.draws.{i}.cold.{COLD_ARM}.{field} != "
                                    f"meta.a0_probes[{i}] — the probe block is the same run")
    if problems:
        raise ValueError("; ".join(problems))

    ceiling_drift = []
    for tid in admitted:
        for i in sorted(draws[tid]):
            for label, rec in [("cold", draws[tid][i]["cold"][COLD_ARM])] + \
                    [("hot", draws[tid][i]["hot"][arm]) for arm in HOT_ARMS]:
                if isinstance(rec, dict) and rec.get("output_ceiling_tokens") != ceiling:
                    ceiling_drift.append(f"{tid}#{i}.{label}="
                                         f"{rec.get('output_ceiling_tokens')!r}")
    recorder_drift = [(tid, i) for tid in admitted for i in sorted(draws[tid])
                      if draws[tid][i]["recorder"].get("output_ceiling_tokens") != RECORDER_CEILING]

    cold = {tid: [draws[tid][i]["cold"][COLD_ARM] for i in range(1, n + 1)] for tid in admitted}
    hot = {arm: {tid: [draws[tid][i]["hot"][arm] for i in range(1, n + 1)] for tid in admitted}
           for arm in HOT_ARMS}
    recorder = {tid: [draws[tid][i]["recorder"] for i in range(1, n + 1)] for tid in admitted}

    def flat(arm):
        return [r for tid in admitted for r in hot[arm][tid]]

    hot_f = {arm: flat(arm) for arm in HOT_ARMS}
    cold_f = [r for tid in admitted for r in cold[tid]]

    # ---- the union endpoint (section 5.3), per draw, per arm ----
    endpoints, order = [], []
    for tid in admitted:
        for i in range(1, n + 1):
            ep = union_endpoint(draws[tid][i], props)
            ep["tid"], ep["draw"] = tid, i
            endpoints.append(ep)
            order.append((tid, i))

    def p_union(arm):
        ev = [e for e in endpoints if e["evaluable"]]
        sat = [e for e in ev if e["satisfied"][arm]]
        return len(sat), len(ev)

    k_u, n_eval = p_union(TREATMENT)
    s_u, _ = p_union(CONTROL)
    f_u, _ = p_union(FIELD)
    p_u = (k_u / n_eval) if n_eval else 0.0
    p_val = fisher_greater(k_u, n_eval - k_u, s_u, n_eval - s_u) if n_eval else 1.0
    union_incl_target = [f"{e['tid']}#{e['draw']}" for e in endpoints
                         if e["evaluable"] and e["has_target"]]
    union_excl_target = [f"{e['tid']}#{e['draw']}" for e in endpoints
                         if e["evaluable"] and not e["has_target"]]
    union_empty = [f"{e['tid']}#{e['draw']}" for e in endpoints
                   if e["comparable"] and not e["union"]]
    non_comparable = [f"{e['tid']}#{e['draw']}" for e in endpoints if not e["comparable"]]
    sizes = [len(e["union"]) for e in endpoints if e["evaluable"]]
    card = {}
    for s in sizes:
        card[s] = card.get(s, 0) + 1
    multi = sum(1 for s in sizes if s >= 2)
    singleton_all = bool(sizes) and multi == 0

    notes.append(f"union endpoint: EVALUABLE (non-empty union on a comparable baseline) on "
                 f"{n_eval}/{n} draws; N/A — empty union on {len(union_empty)} {union_empty}, "
                 f"non-comparable cold baseline on {len(non_comparable)} {non_comparable}")
    notes.append(f"union contains the CORE property on {len(union_incl_target)}/{n_eval} evaluable "
                 f"draws {union_incl_target}; contains only other properties on "
                 f"{len(union_excl_target)} {union_excl_target} (reported separately, never counted "
                 "— section 5.3 clause 3)")
    notes.append(f"union cardinality distribution: " + (", ".join(
        f"|union|={s} on {c} draw(s)" for s, c in sorted(card.items())) or "no evaluable draw")
        + f"; p_union_multi = {multi}/{n_eval}" + (
            " — the union is a SINGLETON on every evaluable draw: the endpoint is a "
            "SINGLE-PROPERTY READING wearing a set's name and must not be described as constraint "
            "integration (section 6.4 H-4u, HYP-020 section 6 Law 3)" if singleton_all else ""))
    for arm in HOT_ARMS:
        kk, _ = p_union(arm)
        notes.append(f"p_union {arm}: {kk}/{n_eval}"
                     + (f" = {kk / n_eval:.3f}" if n_eval else " (no evaluable draw)"))

    # ---- E2: the delivery bar on the colony read (section 5.2) ----
    ev_rows = [(e, draws[e["tid"]][e["draw"]]["recorder"]) for e in endpoints if e["evaluable"]]
    delivered_rows = [(e, r) for e, r in ev_rows if r["parsed"] is True]
    n_deliv = len(delivered_rows)
    delivered_share = (n_deliv / n_eval) if n_eval else 0.0
    e2_ok = bool(n_eval >= MIN_DENOM and delivered_share >= DELIVERED_FLOOR)
    e2_detail = (f"delivered share of the union endpoint's own denominator {n_deliv}/{n_eval}"
                 + (f" = {delivered_share:.3f}" if n_eval else "")
                 + f" (need >= {DELIVERED_FLOOR:.2f}); power floor: a denominator < {MIN_DENOM} is "
                 "INCONCLUSIVE, never a verdict"
                 + (f"; wilson95 {stats.fmt(stats.wilson_ci(n_deliv, n_eval))}" if n_eval else "")
                 + "; the ITT reading is never dropped (null_dose draws stay in the colony read and "
                   "are labelled)")
    gates.append(("E2 delivery on the colony read (gating)", e2_ok, e2_detail))
    notes.append("E2 ITT: every evaluable draw stays in the colony read; the delivered-only subset "
                 "is reported beside it, never instead of it (section 5.2)")
    dose_census = {d: sum(1 for tid in admitted for r in recorder[tid] if r["dose"] == d)
                   for d in DOSES}
    notes.append(f"E2 delivered-only ITT split: {n_deliv} delivered vs {n_eval - n_deliv} "
                 f"null_dose among {n_eval} evaluable; dose census "
                 + ", ".join(f"{d} {c}" for d, c in dose_census.items())
                 + " (over all draws of the phase)")

    # ---- clean conversion, per arm (section 5.4), against the draw's own cold ----
    clean = {}
    for arm in HOT_ARMS:
        clean[arm] = sum(1 for tid in admitted for i in range(n)
                         if _derived_clean(draws[tid][i + 1]["hot"][arm], cold[tid][i]))

    # ---- E3 the conflict-bearing record integrates (GATING) ----
    e3 = bool(n_eval > 0 and p_u >= UNION_FLOOR and p_val < ALPHA)
    gates.append(("E3 union integration R4 vs R3 (gating)", e3,
                  f"p_union(R4) {k_u}/{n_eval}"
                  + (f" = {p_u:.3f}" if n_eval else " (no evaluable draw)")
                  + f" (need >= {UNION_FLOOR:.2f}) vs p_union(R3) {s_u}/{n_eval}"
                  + (f" = {s_u / n_eval:.3f}" if n_eval else "")
                  + f"; one-sided exact p={p_val:.4f} (need < {ALPHA:.2f}); "
                  + (f"wilson R4 {stats.fmt(stats.wilson_ci(k_u, n_eval))} vs R3 "
                     f"{stats.fmt(stats.wilson_ci(s_u, n_eval))}" if n_eval else "")))

    # ---- E3b clean conversion (GATING) ----
    gates.append(("E3b clean conversion R4 (gating)", clean[TREATMENT] >= MIN_CLEAN,
                  f"clean_conversion(R4) {clean[TREATMENT]}/{n} (need >= {MIN_CLEAN}); R3 "
                  f"{clean[CONTROL]}/{n}, C1_field {clean[FIELD]}/{n} — a union satisfaction "
                  "excluding the CORE property cannot satisfy this (section 5.3 clause 3)"))

    # ---- E4 attribution: the RECORD, not the field (GATING) ----
    e4 = bool(k_u > f_u)
    gates.append(("E4 attribution: R4 vs C1_field (gating)", e4,
                  f"p_union(R4) {k_u}/{n_eval} vs p_union(C1_field) {f_u}/{n_eval} — strictly "
                  f"greater required; otherwise the field, not the record, is doing the work and no "
                  "content claim may be made (section 5.5)"))

    # ---- H-2 the field alone (reported, non-gating) ----
    gates.append(("H-2 the field alone (reported)", True,
                  f"p_union(C1_field) {f_u}/{n_eval} vs A0_cold (0 by construction: the union is "
                  f"defined against the cold baseline's own failures); R3 - C1 {s_u - f_u} and "
                  f"R4 - C1 {k_u - f_u} draw(s) — the record's contribution with the field held "
                  "identical. CAVEAT (declared in section 11.2): with the colony geometry fixed as "
                  "field+artifacts together, C1 - A0 cannot separate the stigmergic field from "
                  "ordinary artifact reuse (HYP-014 section 3's C0, deferred)"))

    # ---- H-3 the endpoint profile (HYP-019 P2) (reported, non-gating) ----
    tgt = {arm: sum(r["conversion"] for r in hot_f[arm]) for arm in HOT_ARMS}
    gates.append(("H-3 endpoint profile: conversion vs clean/union (reported)", True,
                  "target conversion " + ", ".join(f"{arm} {tgt[arm]}/{n}" for arm in HOT_ARMS)
                  + "; clean conversion " + ", ".join(f"{arm} {clean[arm]}/{n}"
                                                      for arm in HOT_ARMS)
                  + "; union " + ", ".join(f"{arm} {p_union(arm)[0]}/{n_eval}" for arm in HOT_ARMS)
                  + " — the predicted trade (rung 3 ahead on raw conversion, rung 4 ahead on "
                    "clean/union) is readable here and deliberately does not gate"))

    # ---- H-4' discipline (blocking). Computed and PRINTED BEFORE the replay re-derivation. ----
    every = cold_f + hot_f[FIELD] + hot_f[CONTROL] + hot_f[TREATMENT]
    cov_min = min(r["reasoning_coverage"] for r in every)
    c_unsup = sum(r["unsupported_completions"] for r in hot_f[FIELD] + hot_f[CONTROL]
                  + hot_f[TREATMENT])
    gates.append(("H-4a traces", cov_min == 1.0,
                  f"min reasoning coverage {cov_min:.3f} over all {len(every)} runs (need 1.000)"))
    gates.append(("H-4b unsupported", c_unsup == 0, f"colony total unsupported {c_unsup}"))

    # H-4c-prime (Law 1): the per-round geometry bound, ONE definition on every arm. The cross-arm
    # comparison is reported and never gating (a comparison against a constant is a veto).
    dup_bad = []
    for arm in COLONY_ARMS:
        for tid in admitted:
            for i in range(1, n + 1):
                dpr = draws[tid][i]["hot"][arm]["duplication_per_round"]
                if any(d > DUPLICATION_ROUND_MAX for d in dpr):
                    dup_bad.append(f"{tid}#{i}.{arm}={dpr}")
    dup_means = {}
    for arm in COLONY_ARMS:
        vals = [d for tid in admitted for i in range(1, n + 1)
                for d in draws[tid][i]["hot"][arm]["duplication_per_round"]]
        dup_means[arm] = mean(vals)
    solo_vals = [d for r in cold_f for d in r["duplication_per_round"]]
    dup_report = ("  ".join(f"{arm} per-round mean {dup_means[arm]:.3f}" for arm in COLONY_ARMS)
                  + f"  {COLD_ARM} (solo, measured by the same formula) "
                  + f"{mean(solo_vals):.3f}")
    gates.append((f"H-4c' duplication per round <= {DUPLICATION_ROUND_MAX}", not dup_bad,
                  f"per-round bound on every colony arm and every round (one definition, "
                  f"len(files) - len(set(files)) over a round's own worker files): "
                  + ("holds on all draws" if not dup_bad else f"VIOLATED at {dup_bad[:6]}") +
                  f"; reported, NOT gating: {dup_report}"))

    modes_ok = all((r["checker_state"] == "FAIL") == (r["failure_mode"] in FAILURE_MODES)
                   for r in cold_f)
    u_events = [e for tid in admitted for i in range(n)
                for e in (draws[tid][i + 1]["cold"][COLD_ARM]["unemitted_events"]
                          + sum((draws[tid][i + 1]["hot"][arm]["unemitted_events"]
                                 for arm in HOT_ARMS), []))]
    n_unemitted = sum(r["unemitted_claims"] for r in cold_f + hot_f[FIELD] + hot_f[CONTROL]
                      + hot_f[TREATMENT])
    gates.append(("H-4d recording site", modes_ok,
                  f"failure_mode on every cold run: {modes_ok}; UNEMITTED claims recorded with "
                  f"their own tokens/latency/cost: {len(u_events)} itemised event(s) across "
                  f"{n_unemitted} claim(s) (re-claimed "
                  f"{sum(r['unemitted_reclaims'] for r in cold_f + hot_f[FIELD] + hot_f[CONTROL] + hot_f[TREATMENT])})"))

    # H-4e-prime (Law 2): reading-SET consistency, not exact-sample reproduction.
    replay_bad = []
    for arm in HOT_ARMS:
        for i in range(n):
            r = hot_f[arm][i]
            if r["replayed_exit"] != r["recorded_exit"]:
                replay_bad.append((arm, i + 1, "exit"))
            elif any(r["replayed_vector"][p] not in r["recorded_reading_sets"][p] for p in props):
                replay_bad.append((arm, i + 1, "reading outside the recorded set"))
    for i in range(n):
        r = cold_f[i]
        if r["replayed_exit"] != r["recorded_exit"]:
            replay_bad.append((COLD_ARM, i + 1, "exit"))
        elif any(r["replayed_vector"][p] not in r["recorded_reading_sets"][p] for p in props):
            replay_bad.append((COLD_ARM, i + 1, "reading outside the recorded set"))
    h4e = not replay_bad
    flakes = [f"{arm}#{i}" for arm, i, _ in replay_bad] or []
    gates.append(("H-4e' replay consistency (reading sets)", h4e,
                  (f"replayed_exit == recorded_exit and every replayed per-property reading a "
                   f"MEMBER of that property's recorded k={READING_SET_K} reading set, on all "
                   f"{len(every)} trajectories"
                   + (" — re-derived from the trajectory files at gate time in LIVE mode, where a "
                      "disagreement is a refusal (stronger than this clause)" if mode == "live"
                      else " — fixture mode: internal coherence only, not re-derived"))
                  if h4e else f"replay disagrees on {len(replay_bad)} trajectory(s): "
                              f"{replay_bad[:8]}"))

    ceil_ok = ceiling is not None and not ceiling_drift
    rec_ceil_ok = not recorder_drift
    tok_ok = all(isinstance(r["completion_tokens"], list) and r["completion_tokens"]
                 for r in every)
    h4f = bool(ceil_ok and tok_ok and rec_ceil_ok)
    gates.append(("H-4f per-call completion tokens + both ceilings", h4f,
                  f"per-call completion tokens recorded on every arm: {tok_ok}; workers' per-call "
                  f"output ceiling {ceiling} recorded and constant across all {len(every)} runs: "
                  f"{ceil_ok}" + ("" if ceil_ok else f" — drifted on {ceiling_drift[:6]}")
                  + f"; recorder ceiling {RECORDER_CEILING} recorded and constant on all "
                  f"{len(endpoints)} recorder blocks: {rec_ceil_ok}"
                  + ("" if rec_ceil_ok else f" — drifted on {recorder_drift[:6]}")))

    # H-4g: the assembled blocks are additive and coupling-only, and carry the recorder's own
    # content; the sentinel is absent everywhere.
    g_bad = []
    for tid in admitted:
        for i in range(1, n + 1):
            d = draws[tid][i]
            r3b, r4b = d["rho"]["rung3_block"], d["rho"]["rung4_block"]
            rb = d["recorder"]
            if d["rho"]["applicable"]:
                if not r4b.startswith(r3b) or any(
                        ln.strip() and not ln.startswith(COUPLING_PREFIXES)
                        for ln in r4b[len(r3b):].splitlines()):
                    g_bad.append(f"{tid}#{i} (not additive/coupling-only)")
                    continue
                if rb["dose"] == "null_dose":
                    if r4b != r3b:
                        g_bad.append(f"{tid}#{i} (null_dose but the blocks differ)")
                    continue
                payload = _coupling_payload(r4b, r3b)
                if payload is None:
                    g_bad.append(f"{tid}#{i} (coupling lines not parseable)")
                    continue
                hyp, cp = payload
                want_cp = rb["coupled_property"] or "null"
                if " ".join(hyp.split()) != " ".join(str(rb["causal_hypothesis"]).split()):
                    g_bad.append(f"{tid}#{i} (handed COUPLING != the recorder's hypothesis)")
                if cp != want_cp:
                    g_bad.append(f"{tid}#{i} (handed COUPLED_PROPERTY {cp!r} != {want_cp!r})")
            elif r3b or r4b:
                g_bad.append(f"{tid}#{i} (non-applicable draw carries a record)")
            if SENTINEL in r3b or SENTINEL in r4b:
                g_bad.append(f"{tid}#{i} (sentinel)")
    gates.append(("H-4g handed blocks: additive, coupling-only, recorder-faithful", not g_bad,
                  "R4 = R3 + the section 3 COUPLING/COUPLED_PROPERTY lines (carrying exactly the "
                  "recorder's own content) on every applicable draw, the rung-3 block itself on "
                  f"every null_dose draw, and the EMPTY block otherwise; {SENTINEL!r} absent from "
                  f"all {2 * n} assembled strings: {'yes' if not g_bad else f'NO — {g_bad[:6]}'}"))

    rec_bad = []
    for tid in admitted:
        for i in range(1, n + 1):
            v = recorder_violations(draws[tid][i], props)
            if v:
                rec_bad.append(f"{tid}#{i}: {'; '.join(v)}")
    n_coupled = sum(1 for tid in admitted for r in recorder[tid] if r["dose"] == "coupled")
    n_null = sum(1 for tid in admitted for r in recorder[tid] if r["dose"] == "null_dose")
    n_failed_rec = sum(1 for tid in admitted for r in recorder[tid]
                       if r["rung4_recorder_failed"] is True)
    n_retries = sum(1 for tid in admitted for r in recorder[tid] if len(r["attempts"]) == 2)
    gates.append(("H-4h recorder protocol", not rec_bad,
                  f"one call per draw (plus the declared retry on parse failure) on all "
                  f"{len(endpoints)} draws: {n_retries} retry(ies) spent, parseable or "
                  f"rung4_recorder_failed ({n_failed_rec} failed), visibility recorded: "
                  f"{'yes' if not rec_bad else f'NO — {rec_bad[:3]}'}; dose (machine-readable, no "
                  f"text classifier): {n_coupled}/{len(endpoints)} coupled, {n_null} null_dose"))
    gates.append(("H-4i diversity (reported)", True,
                  "diversity: cold " + f"{mean([r['diversity'] for r in cold_f]):.2f}"
                  + ", " + ", ".join(f"{arm} {mean([r['diversity'] for r in hot_f[arm]]):.2f}"
                                     for arm in HOT_ARMS)))
    gates.append(("H-4u union disclosure (reported)", True,
                  f"union cardinality distribution "
                  + (", ".join(f"|union|={s} on {c}" for s, c in sorted(card.items()))
                     or "n/a")
                  + f"; empty union is N/A, never a pass ({len(union_empty)} draw(s)); "
                  f"non-comparable baseline is N/A, reported ({len(non_comparable)} draw(s)); "
                  f"p_union_multi = {multi}/{n_eval}"
                  + ("; SINGLETON ON EVERY EVALUABLE DRAW — a single-property reading, not "
                     "constraint integration" if singleton_all else "")
                  + "; the mirror property " + MIRROR_PROPERTY.split('_')[1] + " pass rate per arm: "
                  + ", ".join(f"{arm} "
                              f"{sum(1 for r in hot_f[arm] if r['recorded_vector'][MIRROR_PROPERTY])}/{n}"
                              for arm in HOT_ARMS)))
    h4 = all(passed for gid, passed, _ in gates
             if gid.startswith("H-4") and "(reported)" not in gid)

    # ---- reported readings (section 5.6) ----
    for arm, recs in ((COLD_ARM, cold_f), (FIELD, hot_f[FIELD]), (CONTROL, hot_f[CONTROL]),
                      (TREATMENT, hot_f[TREATMENT])):
        vec = " ".join(f"{p.split('_')[1]}="
                       f"{sum(1 for r in recs if r['recorded_vector'][p])}/{n}" for p in props)
        notes.append(f"vector {arm}: {vec}; solve (exit 0) {sum(r['success'] for r in recs)}/{n}; "
                     f"cost ${sum(r['cost_usd'] for r in recs):.6f} over "
                     f"{sum(r['tool_calls'] for r in recs)} calls; wall-clock "
                     f"{sum(r['wall_clock_s'] for r in recs):.0f}s")
    for arm in HOT_ARMS:
        named = 0
        for tid in admitted:
            for i in range(n):
                named_props = [p.split("::")[-1] for p in draws[tid][i + 1]["rho"]["properties"]]
                if named_props and all(draws[tid][i + 1]["hot"][arm]["recorded_vector"][p]
                                       for p in named_props):
                    named += 1
        notes.append(f"rho-named rate {arm}: {named}/{n}")
    rec_cost = sum(r["cost_usd"] for tid in admitted for r in recorder[tid])
    rec_calls = sum(r["tool_calls"] for tid in admitted for r in recorder[tid])
    notes.append(f"recorder line item: ${rec_cost:.6f} over {rec_calls} call(s) "
                 f"({rec_calls / max(1, len(endpoints)):.2f} calls/draw); included in every cost "
                 "reading above by registration (section 3.1)")
    unem = [r for r in every if r["unemitted_claims"]]
    if unem:
        notes.append("UNEMITTED (never censored, section 5.7): " + "; ".join(
            f"{len(r['unemitted_events'])} event(s), tokens "
            f"{sum(e['tokens'] for e in r['unemitted_events'])}, cost "
            f"${sum(e['cost_usd'] for e in r['unemitted_events']):.6f}, latency "
            f"{sum(e['latency_s'] for e in r['unemitted_events']):.1f}s"
            for r in unem[:6]) + (f" … {len(unem)} runs total" if len(unem) > 6 else ""))
    else:
        notes.append("UNEMITTED: no claim absorbed zero files anywhere in the corpus")
    solved = [(arm, i + 1) for arm in HOT_ARMS for i in range(n) if hot_f[arm][i]["success"]]
    if solved:
        notes.append(f"NAMED EVENT: exit 0 (a full solve of the conflict) at {solved}")
    for arm in HOT_ARMS:
        k = clean[arm]
        notes.append(f"cost per cleanly-converted draw {arm}: "
                     + ("n/a (0 clean conversions)" if not k else
                        f"${sum(r['cost_usd'] for r in hot_f[arm]) / k:.6f}"))
    notes.append(f"critical path: sum wall-clock {sum(r['wall_clock_s'] for r in every):.0f}s over "
                 f"{len(every)} serialized runs (the runner serialises — never a parallelism "
                 "result)")
    notes.append(f"per-call completion tokens: max "
                 f"{max((max(r['completion_tokens']) for r in every), default=0)} vs the workers' "
                 f"ceiling {ceiling} on all {len(every)} runs; recorder ceiling {RECORDER_CEILING} "
                 f"on all {len(endpoints)} recorder blocks (I-1, deliberately different from the "
                 "workers')")

    # ---- kill condition (section 6.6): zero union satisfaction in BOTH rung arms at N=15 ----
    kill = (n_eval > 0 and n == N_PRIMARY and p_union(CONTROL)[0] == 0
            and p_union(TREATMENT)[0] == 0)
    notes.append(("KILL TRIPPED: " if kill else "kill clear — ")
                 + f"the union bar is satisfied on R3 {p_union(CONTROL)[0]}/{n_eval} and R4 "
                   f"{p_union(TREATMENT)[0]}/{n_eval} evaluable draws at N={n} (the kill needs "
                   f"zero in BOTH at N={N_PRIMARY}; cost is not read by this kill)")

    # ---- refutation route (section 6.7): rung 3 integrates significantly more than rung 4 ----
    ref_p = fisher_greater(s_u, n_eval - s_u, k_u, n_eval - k_u) if n_eval else 1.0
    refuted = n_eval > 0 and s_u > k_u and ref_p < ALPHA
    if refuted:
        notes.append(f"REFUTED: p_union(R3) {s_u}/{n_eval} > p_union(R4) {k_u}/{n_eval} (one-sided "
                     f"exact p={ref_p:.4f}) — the property-naming record integrates better than the "
                     "conflict-bearing one")

    # ---- LIVE ground truth, AFTER the H-4 block has been computed (section 6.5) ----
    if mode == "live":
        trajectory_problems = _live_trajectory_problems(results, draws, props, source_path, notes)
        if trajectory_problems:
            raise Refusal(gates, trajectory_problems)

    if n_eval < MIN_DENOM:
        verdict = "INCONCLUSIVE"
        notes.append(f"INCONCLUSIVE (exit 4): the union endpoint is evaluable on {n_eval} draw(s), "
                     f"below the power floor of {MIN_DENOM} — the study cannot be read, and this is "
                     "not a verdict (section 5.2)")
    elif not e2_ok:
        verdict = "INCONCLUSIVE"
        notes.append(f"INCONCLUSIVE (exit 4): E2 — the treatment was handed its own parsed content "
                     f"on {n_deliv}/{n_eval} evaluable draws ({delivered_share:.3f}), below "
                     f"{DELIVERED_FLOOR:.2f}; a content test on an under-delivered record is the "
                     "failure this experiment exists to avoid")
    elif kill or refuted:
        verdict = "CLOSE"
        notes.append("the record's content is not the variable at any rung: the mechanism claim is "
                     "dropped rather than parked (sections 6.6/6.7)")
    elif e3 and clean[TREATMENT] >= MIN_CLEAN and e4 and h4:
        verdict = "GRADUATE"
        notes.append("a rung-4 conflict-bearing, agent-authored record produces constraint "
                     "integration (union satisfaction including the CORE property, with no "
                     "regression) where the byte-identical rung-3 record does not, above the field "
                     f"arm, at a rate >= {UNION_FLOOR:.2f}, ON A DRAW SET WHERE THE RECORD WAS "
                     "ACTUALLY DELIVERED — REPLICATED-LIVE at N="
                     f"{n} (intervals reported); a stronger grade needs the second cohort "
                     "(section 6.8). The claim adopted is constraint integration — explicitly not a "
                     "solve rate, not \"colony beats sovereign\", and not \"collective "
                     "intelligence\" (METHOD-003 section 1)")
    else:
        verdict = "PARK"
        if not h4:
            notes.append("H-4' discipline failed — blocked from GRADUATE (section 6.5 lists H-4 as "
                         "blocking, not closing)")
        elif e3 and clean[TREATMENT] < MIN_CLEAN:
            notes.append("the union bar is met by R4 but no clean conversion is attributable to it "
                         "— E3b fails (SYN-011 section 1: not a win without one)")
        elif e3 and not e4:
            notes.append("E4 fails: the no-record field arm matches or beats the treatment, so the "
                         "record is not the variable (section 5.5)")
        else:
            notes.append("integration present but below the bar or not significant, or zero "
                         "integration without the kill's both-arms condition (section 6.8)")
    return gates, verdict, notes


# ---------------------------------------------------------------- main

def main():
    args = sys.argv[1:]
    if "-h" in args or "--help" in args:
        print(__doc__)
        return 0
    res_path = Path(args[0]) if args else (EXP / "results.json")
    try:
        results = json.loads(res_path.read_text())
    except FileNotFoundError:
        print(f"ERROR: no results file at {res_path} (live runs not done yet?)")
        return 3
    except json.JSONDecodeError as e:
        print(f"ERROR: results file is not valid JSON: {e}")
        return 3

    # A-0 shape errors surface before anything else (no seal needed to spot a bad record).
    try:
        a0_state, _, a0_problems, _adm, _park = a0_derivation(results, properties())
    except ValueError as e:
        print(f"ERROR: cannot derive A-0: {e}")
        return 3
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
    print(f"SEAL CHECK: INTACT ({'/'.join(freeze_exp014.SNAPSHOTS)} match FREEZE.json)")

    def print_gates(gates, notes):
        print("\nGATE:")
        for gid, passed, detail in gates:
            print(f"  [{'PASS' if passed else 'FAIL'}] {gid}: {detail}")
        for n_ in notes:
            print(f"  (i) {n_}")

    try:
        gates, verdict, notes = evaluate(results, source_path=res_path)
    except Refusal as e:
        # the H-4 block prints FIRST, then the refusal that could not hide it (section 6.5)
        print_gates(e.gates, [])
        print("\nREPLAY REFUSAL (exit 3, no verdict):")
        for p in e.problems:
            print(f"  ! {p}")
        print("The record does not describe its own trajectory. No verdict.")
        return 3
    except (KeyError, TypeError, ValueError) as e:
        print(f"ERROR: results file unusable {type(e).__name__}: {e} "
              "(see results.template_014.json)")
        return 3

    print_gates(gates, notes)
    print(f"\nVERDICT: {verdict}")
    if verdict == "INCONCLUSIVE":
        print("(diagnostic only — not a promotion)")
    elif verdict == "INSTRUMENT":
        print("(instrument finding — not a verdict about colonies or records)")
    return VERDICT_EXIT[verdict]


if __name__ == "__main__":
    sys.exit(main())
