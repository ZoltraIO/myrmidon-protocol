"""EXP-013 promotion gate. Keeper: evaluates the A-0 dual-admission precondition,
H-1 (union integration, GATING), H-1b (clean conversion, gating), H-2 (the field alone,
reported), H-3 (the endpoint profile, reported), H-4 (blocking discipline), the kill
condition and the refutation route, and prints GRADUATE / PARK / CLOSE / INCONCLUSIVE.

Pre-registered gate: every threshold below is byte-identical to
experiments/EXP-013/brief.md section 6 (pre-registered 2026-09-13, before any live call),
and the design artifact experiments/EXP-013/design/power_bars_013.txt prints the same
arithmetic. The order of evaluation is part of the registration. Per LAB_RULES section 9,
editing this verdict math after results exist needs sign-off.

WHAT IS NEW IN EXP-013 (all pre-results, inherited from the brief rather than invented here):
  * the variable is the RECORD'S CONTENT, not the colony. Four runs per draw: `A0_cold`
    (solo, no record, no hill -- A-0 evidence and the draw's cold baseline), and three
    byte-identically seeded 3-worker/3-region colony arms that differ ONLY in the record
    block handed: `C1_field` (none), `R3` (the verifier's rung-3 record), `R4` (rung 3 plus
    an agent-authored coupling hypothesis -- the TREATMENT);
  * the primary endpoint is the CONSTRAINT-INTEGRATION UNION, computed with the auditor's
    own definitions (scripts/constraint_audit.py, METHOD-003 sections 2-3), NOT the exit-0
    solve rule and NOT the target conversion. The target conversion is reported (H-3) and
    is explicitly not the gate;
  * a draw's union is the set of properties its cold baseline FAILED that at least one hot
    arm PASSED. An arm satisfies the union bar on a draw iff (1) the union is non-empty,
    (2) the cold baseline is COMPARABLE (a COLLECTION/CRASHED baseline renders no property
    vector, so nothing is attributable to the arm), (3) the union CONTAINS the target
    property `test_iii_transient_failure_still_commits_once` -- a union satisfaction that
    excludes the property the record named is a weaker event, reported separately and never
    counted -- and (4) the arm passes every property in the union with no property it did
    not previously fail now failing. Vacuously-true cases are N/A, never a pass (the two
    repairs recorded in research/traces/constraint_integration.json);
  * H-1 is `p_union(R4) >= 0.30 AND one-sided exact p < 0.05 vs R3`; H-1b is
    `clean_conversion(R4) >= 1`. The kill (section 6.4) is the union satisfied on ZERO
    evaluable draws in BOTH `R3` and `R4` at N = 15; the refutation route (section 6.5) is
    `p_union(R3) > p_union(R4)` with one-sided exact p < 0.05;
  * the RECORDER is a first-class part of the record path: one rostered model call per draw
    in R4's draws, recorded per draw (visibility window, strict two-field output, dose,
    cost/tokens/latency), intention-to-treat; an unparseable reply is `rung4_recorder_failed`
    and the draw is reported, never silently re-authored (brief section 3.1-3.2);
  * RELIABILITY IS FIRST-CLASS: every record carries per-call completion tokens and the
    harness's per-call output ceiling (asserted constant), and every UNEMITTED claim is
    recorded with its own tokens, latency and cost even when the region is later reclaimed
    (METHOD-003 section 4, TRACE-003 section 5);
  * `R3` and `R4` are handed blocks at the SAME position with the same length budget that
    differ ONLY in the section 3 coupling lines (H-4g), the `Injected failure` sentinel is
    asserted absent from every assembled string, and the hill seed is identical across the
    three colony arms by construction (asserted with the rest of the geometry, H-4j).

Reads:
  experiments/EXP-013/results.json        (live-run records; schema in results.template_013.json)
  experiments/EXP-013/tasks/FREEZE.json   (snapshot seal, written by scripts/freeze_exp013.py)
  experiments/EXP-013/tasks/J-01/attempt-2/check/spec_j1a2.py  (property ids, read-only)

Does:
  1. Verifies the seal: re-hashes J-01/attempt-2 with the keeper's own exclusion rules
     (imported from scripts/freeze_exp013.py, single source of truth). Any mismatch ->
     TAMPERED, no verdict.
  2. Evaluates A-0 (dual admission) over the probe records, then the union endpoint, H-1,
     H-1b, H-2, H-3, H-4, and reports the per-property vectors, the solve rate, the
     recorder's dose split, UNEMITTED accounting, latency and cost.
  3. Reports the kill condition and the refutation route.

Verdict mapping (brief section 6.6):
  A-0 unmet                                     -> INCONCLUSIVE (exit 4; never a pass)
  kill tripped OR the refutation route fires    -> CLOSE (exit 2)
  H-1 AND H-1b AND H-4 hold                     -> GRADUATE (exit 0)
  otherwise                                     -> PARK (exit 1)
Exit codes: 0 GRADUATE, 1 PARK, 2 CLOSE, 3 TAMPERED-or-ERROR, 4 INCONCLUSIVE.

H-4 is blocking (it can withhold a GRADUATE, it cannot force a CLOSE). H-2 and H-3 are
reported. This script judges runs; it never runs tasks, never writes hill state.
"""

import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
EXP = LAB / "experiments" / "EXP-013"
TASKS = EXP / "tasks"

# --- Pre-registered constants (brief section 6; sign-off required to change) ---
CONV_PROPERTY = "test_iii_transient_failure_still_commits_once"   # the named property
UNION_FLOOR = 0.30         # section 6.3 H-1: p_union(R4) >= 0.30
ALPHA = 0.05               # section 6.3 H-1: one-sided exact p < 0.05
MIN_CLEAN = 1              # section 6.3 H-1b: clean_conversion(R4) >= 1
PROBE_N = 5                # section 6.1: the first five draws' cold solo runs
PROBE_MIN_PROPERTY = 3     # section 6.1: >=3/5 PROPERTY-level FAILs
PROBE_MIN_CORE = 3         # section 6.1: the core property in >=3/5 failing sets
N_PRIMARY = 15             # section 8: HYP-015 section 3 floor, the scored primary
N_COHORT2 = 30             # section 8: pre-authorized second cohort ceiling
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
SPEC_REL = "check/spec_j1a2.py"
VERDICT_EXIT = {"GRADUATE": 0, "PARK": 1, "CLOSE": 2, "INCONCLUSIVE": 4}
VERIFICATION_MODES = ("live", "fixture")
DOSES = ("coupled", "uncoupled")
# The visibility window of the recorder (brief section 3.1), declared so a fixture can
# prove the gate notices a wider or narrower one.
RECORDER_SEES = ("TASK.md", "REGIONS.json", "cold_emitted_artifact", "failing_property_ids")
RECORDER_WITHHELD = ("check/", "FAILURE.md", "assertion_line", "cold_checker_output_tail")
SENTINEL = "Injected failure"
COUPLING_PREFIXES = ("COUPLING:", "COUPLED_PROPERTY:")
# Section 4.1: geometry is HELD, not varied. EXP-012's frozen colony geometry is inherited
# as this experiment's fixed background; worker count is not a variable here (HYP-018).
GEOMETRY = {"workers": 3, "regions": 3, "rounds": 2, "reactivation": True,
            "repair_budget": 1, "max_calls_per_attempt": 40, "max_cost_per_attempt_usd": 8.0}

# Every record must carry these, non-null. `completion_tokens` is PER CALL (section 5.4).
# `handed_record_hash` is deliberately NOT in this tuple: it must be PRESENT on every hot arm
# but it is null for the field arm (which is handed no record at all), so it is checked by
# `_check_draw`, which knows which arm is which.
REC_FIELDS = ("checker_state", "checker_token", "checker_exit", "success", "conversion",
              "recorded_exit", "recorded_vector", "replayed_exit",
              "replayed_vector", "cost_usd", "tool_calls", "rounds", "wall_clock_s",
              "useful_artifacts_per_s", "reasoning_coverage", "duplication",
              "unsupported_completions", "diversity", "unemitted_claims",
              "unemitted_reclaims", "completion_tokens", "output_ceiling_tokens",
              "unemitted_events")

sys.path.insert(0, str(LAB / "scripts"))
sys.path.insert(0, str(LAB / "evaluations"))
sys.path.insert(0, str(EXP / "design"))
import freeze_exp013  # noqa: E402  (keeper of the seal + exclusion rules)
import stats  # noqa: E402          (Wilson / Clopper-Pearson intervals)
import power_bars_013 as pb  # noqa: E402 (the ONE implementation of the exact test)

fisher_greater = pb.fisher_greater

# The task universe is the SEALED SNAPSHOT SET, never a hardcoded pair.
SNAPSHOT_IDS = tuple(dict.fromkeys(s.split("/")[0] for s in freeze_exp013.SNAPSHOTS))
TASK_IDS = SNAPSHOT_IDS   # back-compat alias (fixture verifier prints it)

# H-4e's replay instrument. It is built in phase 3 (brief section 10); until it exists a
# FIXTURE record is still judgeable (internal coherence only) but a LIVE record must refuse:
# the gate never invents the ground truth it cannot derive.
try:
    import diag_exp013  # noqa: E402
except ImportError:      # pragma: no cover - exercised by the missing-instrument path
    diag_exp013 = None


def properties():
    """The five property node ids, in spec order, read from the FROZEN spec."""
    src = (TASKS / freeze_exp013.SNAPSHOTS[0] / SPEC_REL).read_text()
    names = re.findall(r"^def (test_\w+)", src, flags=re.M)
    if len(names) != 5:
        raise ValueError(f"frozen spec {SPEC_REL} declares {len(names)} properties, expected 5")
    return names


def _check_bar_constants():
    """The gate's bar and the design artifact's bar are the same bar, or this refuses."""
    if (UNION_FLOOR, ALPHA) != (pb.CLEAN_FLOOR, pb.ALPHA):
        raise ValueError("gate bar constants disagree with design/power_bars_013.py: "
                         f"gate ({UNION_FLOOR}, {ALPHA}) vs design "
                         f"({pb.CLEAN_FLOOR}, {pb.ALPHA}) — refusing to judge")


def sha256_text(s):
    return "sha256:" + hashlib.sha256(s.encode()).hexdigest()


# ---------------------------------------------------------------- seal check

def verify_seal(freeze):
    """Re-hash frozen snapshots, compare to FREEZE.json. Returns list of problems."""
    problems = []
    for snap in freeze_exp013.SNAPSHOTS:
        try:
            _, dh = freeze_exp013.digest_dir(TASKS / snap)
        except FileNotFoundError:
            problems.append(f"{snap}: directory missing")
            continue
        if dh != freeze["snapshots"][snap]["hash"]:
            problems.append(f"{snap}: hash mismatch (snapshot edited after freeze?)")
    return problems


# ---------------------------------------------------------------- the union endpoint

def union_endpoint(draw, props):
    """Brief section 5.1, with the auditor's definitions (scripts/constraint_audit.py).

    Returns a dict:
      comparable  -- the cold baseline reached the property level (PASS, or a PROPERTY FAIL);
                     a COLLECTION/CRASHED baseline renders no property vector, so every
                     improvement-shaped label on it is N/A rather than a pass;
      union       -- sorted properties the cold baseline FAILED that at least one hot arm
                     PASSED (the union over the draw's arms, as the auditor computes it);
      evaluable   -- comparable and the union is non-empty (the denominator's unit);
      has_target  -- the union contains the named property (clause 3);
      satisfied   -- {arm: bool} clause 4, only ever True on a draw that is evaluable and
                     whose union has the target; an arm must pass every union member and
                     regress nothing the baseline passed.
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
    has_target = CONV_PROPERTY in union
    satisfied = {}
    for arm, vec in arms.items():
        imp = {p for p in props if not base[p] and vec.get(p)}
        reg = {p for p in props if base[p] and not vec.get(p)}
        satisfied[arm] = bool(evaluable and has_target and not reg and set(union) <= imp)
    return {"comparable": comparable, "union": union, "evaluable": evaluable,
            "has_target": has_target, "satisfied": satisfied}


def _derived_conversion(rec):
    """The REPORTED target conversion (section 5.3): the named property rendered passing."""
    return int(rec["checker_state"] in ("PASS", "FAIL")
               and bool(rec["recorded_vector"][CONV_PROPERTY]))


def _derived_clean(rec, baseline):
    """Section 5.2 / the auditor's `clean_conversion`: target FAIL->PASS, nothing regressed.

    The stricter reading is used deliberately and pre-results: ANY property the baseline
    passed that the arm now fails makes the conversion unclean, not only the coupling
    partner (constraint_audit.label computes `reg` over the whole vector, and this gate
    must not be looser than its required companion instrument).
    """
    reg = [p for p in rec["recorded_vector"] if baseline.get(p) and not rec["recorded_vector"][p]]
    return int(_derived_conversion(rec) == 1 and not reg)


# ---------------------------------------------------------------- record integrity

def _check_record(where, rec, props, problems):
    """Coherence of one draw record. Anything inconsistent is a schema error (exit 3).

    failure_mode semantics (inherited from EXP-011/012 and unchanged): recorded ONLY for a
    token-verified FAIL, so a PASS or CRASHED run records null there. A MISSING mode on a
    FAIL is H-4d's discipline clause, not a schema error. A COLLECTION run renders no
    per-property result, so its vector records nothing as passing and it can never convert.
    """
    missing = [f for f in REC_FIELDS if f not in rec or rec[f] is None]
    if missing:
        problems.append(f"{where}: null/missing field(s) {missing} (live run not scored?)")
        return
    if "failure_mode" not in rec:
        problems.append(f"{where}: the failure_mode field is absent (section 3.2 requires it "
                        "on every run record, null included)")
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
        problems.append(f"{where}: FAIL requires a non-zero exit + the checker's own FAIL "
                        f"token (exit={rc}, token={tok!r}) — no token is CRASHED, never a FAIL")
    if state == "CRASHED" and (tok is not None or rc == 0):
        problems.append(f"{where}: CRASHED means no verdict token (or a token disagreeing with "
                        f"the exit code): token={tok!r}, exit={rc}")
    if mode is not None:
        if mode not in FAILURE_MODES:
            problems.append(f"{where}: failure_mode={mode!r} not in {FAILURE_MODES} (or null)")
        if state != "FAIL":
            problems.append(f"{where}: failure_mode {mode!r} on a {state} run — only a "
                            "token-verified FAIL may carry a failure mode")
    if int(rec["success"]) != int(state == "PASS"):
        problems.append(f"{where}: success={rec['success']} disagrees with checker_state "
                        f"{state!r} (only exit 0 is a solve)")
    for field in ("recorded_vector", "replayed_vector"):
        vec = rec[field]
        if not isinstance(vec, dict) or sorted(vec) != sorted(props):
            problems.append(f"{where}: {field} keys {sorted(vec) if isinstance(vec, dict) else vec!r} "
                            f"!= the frozen spec's {len(props)} properties")
            return
    fails = [p for p in props if not rec["recorded_vector"][p]]
    if state == "PASS" and fails:
        problems.append(f"{where}: a PASS token with failing properties {fails} is contradictory")
    if state == "FAIL" and not fails:
        problems.append(f"{where}: a FAIL token with no failing property is contradictory")
    if int(rec["conversion"]) != _derived_conversion(rec):
        problems.append(f"{where}: conversion={rec['conversion']} disagrees with the derived "
                        f"value {_derived_conversion(rec)} (the named property "
                        f"{CONV_PROPERTY} in the recorded vector)")
    for field in ("unemitted_claims", "unemitted_reclaims"):
        if not isinstance(rec[field], int) or rec[field] < 0:
            problems.append(f"{where}: {field}={rec[field]!r} must be an int >= 0 "
                            "(UNEMITTED accounting is recorded, never inferred)")
    # --- section 5.4: per-call completion tokens and the harness ceiling, on EVERY arm ---
    ct = rec["completion_tokens"]
    if (not isinstance(ct, list) or not ct
            or not all(isinstance(n, int) and not isinstance(n, bool) and n > 0 for n in ct)):
        problems.append(f"{where}: completion_tokens={ct!r} must be the PER-CALL completion "
                        "token counts (a non-empty list of positive ints) — section 5.4")
    elif isinstance(rec["tool_calls"], int) and rec["tool_calls"] != len(ct):
        problems.append(f"{where}: completion_tokens has {len(ct)} entries but tool_calls="
                        f"{rec['tool_calls']} — one completion reading per call")
    ceil_ = rec["output_ceiling_tokens"]
    if not isinstance(ceil_, int) or isinstance(ceil_, bool) or ceil_ <= 0:
        problems.append(f"{where}: output_ceiling_tokens={ceil_!r} must be the explicit harness "
                        "per-call output ceiling (a positive int)")
    # --- section 5.4: every UNEMITTED claim is reported with tokens, latency and cost ---
    ev = rec["unemitted_events"]
    if not isinstance(ev, list):
        problems.append(f"{where}: unemitted_events={ev!r} must be a list (may be empty)")
    else:
        for j, e in enumerate(ev, start=1):
            if not isinstance(e, dict) or any(
                    not isinstance(e.get(k), (int, float)) or isinstance(e.get(k), bool)
                    for k in ("tokens", "latency_s", "cost_usd")):
                problems.append(f"{where}.unemitted_events[{j}]: every UNEMITTED claim carries "
                                "its own tokens, latency_s and cost_usd (METHOD-003 section 4)")
        if isinstance(rec["unemitted_claims"], int) and len(ev) != rec["unemitted_claims"]:
            problems.append(f"{where}: unemitted_claims={rec['unemitted_claims']} but "
                            f"{len(ev)} unemitted_events recorded — the count and the "
                            "itemised evidence must agree")


def _check_harness_geometry(results, problems):
    """Section 4.1: geometry is HELD. A drifted harness is a schema error, not a finding.

    `C1_field`, `R3` and `R4` must be byte-identically seeded colonies differing only in the
    handed block, and the per-call output ceiling must be one recorded constant (section 5.4)
    because moving it would move the reliability endpoint at the same time as the record knob.
    """
    h = (results.get("meta", {}) or {}).get("harness")
    if not isinstance(h, dict):
        problems.append("meta.harness missing or not an object — the geometry and the per-call "
                        "output ceiling are recorded parameters, not folklore (section 4.1/5.4)")
        return None
    for k, want in GEOMETRY.items():
        if h.get(k) != want:
            problems.append(f"meta.harness.{k}={h.get(k)!r} but EXP-013 holds {k}={want!r} "
                            "(section 4.1: geometry is inherited, not varied)")
    ceiling = h.get("per_call_output_ceiling_tokens")
    if not isinstance(ceiling, int) or isinstance(ceiling, bool) or ceiling <= 0:
        problems.append(f"meta.harness.per_call_output_ceiling_tokens={ceiling!r} must be the "
                        "explicit per-call output ceiling (section 5.4)")
        return None
    if h.get("seeded_hill_identical_across_arms") is not True:
        problems.append("meta.harness.seeded_hill_identical_across_arms is not True — section "
                        "4.2/4.3: the hill seed is byte-identical across C1_field/R3/R4, so "
                        "the only difference between the arms can be the handed block")
    return ceiling


def _check_recorder(where, rec_block, cold, props, problems):
    """SHAPE of the recorder block (brief section 3.1-3.2). A missing or ill-typed field is a
    schema error (exit 3); whether the protocol was actually FOLLOWED is H-4h's clause, which
    can fail and park (`recorder_violations`). The two are deliberately separate: a record that
    does not describe its own fields cannot be judged, while a record that describes them
    truthfully and badly has an answer.
    """
    if not isinstance(rec_block, dict):
        problems.append(f"{where}.recorder: missing or not an object (section 3.1 requires the "
                        "recorder call and its result to be recorded per draw)")
        return
    for f in ("invoked", "parsed", "rung4_recorder_failed", "causal_hypothesis",
              "coupled_property", "dose", "source_visibility", "cost_usd", "latency_s",
              "tool_calls", "completion_tokens"):
        if f not in rec_block:
            problems.append(f"{where}.recorder: missing {f!r}")
            return
    for f in ("invoked", "parsed", "rung4_recorder_failed"):
        if not isinstance(rec_block[f], bool):
            problems.append(f"{where}.recorder.{f}={rec_block[f]!r} must be a boolean")
    if rec_block["causal_hypothesis"] is not None \
            and not isinstance(rec_block["causal_hypothesis"], str):
        problems.append(f"{where}.recorder.causal_hypothesis must be a string or null")
    if rec_block["coupled_property"] is not None \
            and not isinstance(rec_block["coupled_property"], str):
        problems.append(f"{where}.recorder.coupled_property must be a property id or null")
    if rec_block["dose"] not in DOSES:
        problems.append(f"{where}.recorder.dose={rec_block['dose']!r} not in {DOSES}")
    if not isinstance(rec_block["tool_calls"], int) or isinstance(rec_block["tool_calls"], bool):
        problems.append(f"{where}.recorder.tool_calls={rec_block['tool_calls']!r} must be an int")
    for f in ("cost_usd", "latency_s"):
        if not isinstance(rec_block[f], (int, float)) or isinstance(rec_block[f], bool):
            problems.append(f"{where}.recorder: {f}={rec_block[f]!r} must be recorded as a "
                            "number (a first-class line item, section 3.1)")
    ct = rec_block["completion_tokens"]
    if (not isinstance(ct, list) or not ct
            or not all(isinstance(n, int) and not isinstance(n, bool) and n > 0 for n in ct)):
        problems.append(f"{where}.recorder: completion_tokens={ct!r} must be the per-call count(s)")
    vis = rec_block["source_visibility"]
    if not isinstance(vis, dict) or not isinstance(vis.get("seen"), list) \
            or not isinstance(vis.get("withheld"), list):
        problems.append(f"{where}.recorder.source_visibility: must record what the recorder "
                        "saw and what it was withheld from, as lists (section 3.1)")


def recorder_violations(draw, props):
    """H-4h's clause (section 6.3h): was the registered protocol actually followed?

    Facts only, computed from the fields the schema already validated. A violation here PARKS
    (H-4 is blocking, never closing); it is not a schema error, because the record is truthful
    about what happened -- the lab's answer is then "the protocol was not followed", which is
    a result, not a crash.
    """
    r = draw["recorder"]
    cold = draw["cold"][COLD_ARM]
    out = []
    if r["invoked"] is not True:
        out.append("not invoked")
    if r["tool_calls"] != 1:
        out.append(f"tool_calls={r['tool_calls']} (exactly one recorder call per draw)")
    if r["parsed"] == r["rung4_recorder_failed"]:
        out.append("parsed and rung4_recorder_failed are not opposites")
    vis = r["source_visibility"]
    missing = [k for k in RECORDER_SEES if k not in vis["seen"]]
    leaked = [k for k in RECORDER_WITHHELD if k not in vis["withheld"]]
    over = [k for k in vis["seen"] if k in RECORDER_WITHHELD]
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
                 else "uncoupled")
    if r["dose"] != want_dose:
        out.append(f"dose {r['dose']!r} but its own fields derive {want_dose!r}")
    return out


def _check_draw(where, draw, props, problems):
    """One draw: the cold source, the rho/extraction block, the handed blocks, the recorder."""
    for k in ("rho", "recorder", "cold", "hot"):
        if k not in draw:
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
        problems.append(f"{where}.rho: the 'Injected failure' sentinel is not asserted absent "
                        "— refusing to score a leaky handed block")
    _check_record(f"{where}.cold.{COLD_ARM}", cold, props, problems)
    _check_recorder(f"{where}", draw["recorder"], cold, props, problems)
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
        problems.append(f"{where}.rho: a draw with no PROPERTY-level cold failure carries an "
                        "empty record (section 3, as EXP-012 section 5)")
    if not isinstance(rho["assertion"], str) or len(rho["assertion"]) > 240:
        problems.append(f"{where}.rho.assertion must be a string <= 240 chars")
    elif applicable and not rho["assertion"]:
        problems.append(f"{where}.rho.assertion is empty on an applicable draw")
    # --- the handed blocks: same position, same length budget. Whether they differ ONLY in the
    # coupling lines is H-4g's clause (it can fail and park); the sentinel, however, is a
    # redaction failure and refuses a verdict outright (EXP-012's rule, unchanged).
    r3, r4 = rho["rung3_block"], rho["rung4_block"]
    if not isinstance(r3, str) or not isinstance(r4, str):
        problems.append(f"{where}.rho: rung3_block/rung4_block must be strings (the assembled "
                        "handed blocks, as handed)")
        return
    for label, block in (("rung3_block", r3), ("rung4_block", r4)):
        if SENTINEL in block:
            problems.append(f"{where}.rho.{label}: contains the {SENTINEL!r} sentinel — the "
                            "redaction leaked and the draw may not be scored")
    # --- the hashes: the draw's rho hash IS the control's hash, and R4 gets the other block
    want_r3 = sha256_text(r3)
    if rho["handed_record_hash"] != want_r3:
        problems.append(f"{where}.rho.handed_record_hash={rho['handed_record_hash']!r} != the "
                        f"hash of the assembled rung-3 block {want_r3!r}")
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
                            f"{rec.get('handed_record_hash')!r} != {want!r} — {arm} must be "
                            f"handed {'the rung-3 block' if arm == CONTROL else 'the rung-4 block'}")


def _verification_mode(results, source_path, problems):
    """live | fixture — DECLARED, never assumed (inherited from EXP-012 issue-0002)."""
    meta = results.get("meta", {})
    mode = meta.get("verification_mode")
    if mode not in VERIFICATION_MODES:
        problems.append(f"meta.verification_mode={mode!r} must be one of {VERIFICATION_MODES} — "
                        "a record that does not say whether it is live or a fixture cannot be "
                        "judged (H-4e)")
        return None
    marker = results.get("_fixture")
    if mode == "fixture":
        if not isinstance(marker, str) or not marker.strip():
            problems.append("verification_mode 'fixture' without a top-level `_fixture` marker — "
                            "fixture mode must be declared in the file, not claimed by a field")
        if source_path is not None and Path(source_path).name == "results.json":
            problems.append("the record file results.json may not be judged in fixture mode — "
                            "the live record is not a fixture")
    elif marker is not None:
        problems.append("verification_mode 'live' beside a top-level `_fixture` marker — a live "
                        "record is not a fixture")
    return mode


def _live_trajectory_problems(results, draws, props, source_path, notes):
    """H-4e's ground truth: re-derive every LIVE record from its own trajectory.

    For every scored record (the cold arm and the three hot arms of every draw) the record must
    name the trajectory it was read from (`rec['traj'] = {file, sha256}`), the file must live in
    the experiment's trajectory store and hash to that digest, the trajectory's own position
    metadata must match where it is scored, and a FRESH run of the replay instrument on the
    sealed snapshot must reproduce the record's exit, token, vector and failure_mode. Any
    missing file, changed file, out-of-position trajectory or disagreement is a problem, which
    `evaluate` turns into exit 3 — never a verdict.
    """
    if diag_exp013 is None:
        return ["scripts/diag_exp013.py (H-4e's replay instrument) is not present: a LIVE "
                "record cannot be judged — the gate does not invent the ground truth it "
                "cannot derive (brief section 10.3)"]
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

    attempt = freeze_exp013.SNAPSHOTS[0].split("/", 1)[1]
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
                                    "trajectory it was read from (H-4e)")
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
                pos = traj.get("exp013") or {}
                if pos and (pos.get("arm") != arm or pos.get("draw") != draw_no):
                    problems.append(f"tasks.{tid}.{label}: trajectory {tr['file']} says arm/draw "
                                    f"{pos.get('arm')!r}/{pos.get('draw')!r} — it is being "
                                    f"scored at {arm}/{draw_no}")
                    continue
                fresh = diag_exp013.replay(traj, task_src)
                checked += 1
                for field, got, want, what in (
                        ("recorded_exit", fresh["replayed_exit"], rec.get("recorded_exit"),
                         "exit"),
                        ("recorded_vector", fresh["vector"], rec.get("recorded_vector"),
                         "vector"),
                        ("replayed_exit", fresh["replayed_exit"], rec.get("replayed_exit"),
                         "copied replayed exit"),
                        ("replayed_vector", fresh["vector"], rec.get("replayed_vector"),
                         "copied replayed vector"),
                        ("checker_token", fresh["replayed_token"], rec.get("checker_token"),
                         "token"),
                        ("failure_mode", fresh["failure_mode"], rec.get("failure_mode"),
                         "failure mode")):
                    if got != want:
                        problems.append(f"tasks.{tid}.{label}: the fresh replay of "
                                        f"{tr['file']} gives {field}={got!r} but the record's "
                                        f"{what} is {want!r} — the record does not describe the "
                                        "trajectory (H-4e)")
                        break
                if not fresh["replay_agrees"] or not fresh["token_agrees"]:
                    problems.append(f"tasks.{tid}.{label}: trajectory {tr['file']} records exit "
                                    f"{fresh['recorded_exit']!r}/token {fresh['recorded_token']!r} "
                                    f"but replays to {fresh['replayed_exit']!r}/"
                                    f"{fresh['replayed_token']!r}")
    if not problems:
        notes.append(f"LIVE REPLAY: {checked} trajectories re-derived from their own files on the "
                     "sealed snapshot and matched (exit, token, vector, failure_mode) at gate "
                     "time — H-4e's ground truth, not the record's own copy of it")
    return problems


# ---------------------------------------------------------------- A-0 admission

def a0_derivation(results, props):
    """Derive A-0 from the probe records (never read it from meta). Brief section 7."""
    meta = results.get("meta", {})
    probes = meta.get("a0_probes")
    problems = []
    if not isinstance(probes, list):
        return "error", "", ["meta.a0_probes missing or not a list (schema; the A-0 protocol "
                             "has not run)"], [], []
    if len(probes) != PROBE_N:
        return "error", "", [f"meta.a0_probes has {len(probes)} records; the section 7 protocol "
                             f"requires exactly {PROBE_N}"], [], []
    for i, pr in enumerate(probes, start=1):
        for field in ("task", "draw", "checker_state", "recorded_vector",
                      "core_property_failed", "cost_usd", "tool_calls"):
            if not isinstance(pr, dict) or pr.get(field) is None:
                problems.append(f"meta.a0_probes[{i}]: missing {field!r}")
        if "failure_mode" not in (pr if isinstance(pr, dict) else {}):
            problems.append(f"meta.a0_probes[{i}]: the failure_mode field is absent "
                            "(null is legal on a PASS/CRASHED run; absent is not)")
        if problems:
            return "error", "", problems, [], []
        vec = pr["recorded_vector"]
        if sorted(vec) != sorted(props):
            problems.append(f"meta.a0_probes[{i}]: recorded_vector keys != the frozen spec")
        if bool(pr["core_property_failed"]) != (not vec[CONV_PROPERTY]):
            problems.append(f"meta.a0_probes[{i}]: core_property_failed="
                            f"{pr['core_property_failed']} disagrees with its own vector")
        if pr["failure_mode"] is not None and pr["failure_mode"] not in FAILURE_MODES:
            problems.append(f"meta.a0_probes[{i}]: failure_mode={pr['failure_mode']!r} "
                            f"not in {FAILURE_MODES} (or null)")
    if problems:
        return "error", "", problems, [], []

    property_fails = sum(1 for pr in probes if pr["failure_mode"] == "PROPERTY")
    core_fails = sum(1 for pr in probes if pr["failure_mode"] == "PROPERTY"
                     and not pr["recorded_vector"][CONV_PROPERTY])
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
        problems.append(f"meta.admitted_tasks={declared_admitted!r} != derived {admitted!r} "
                        "(an admitted snapshot may not be dropped from the maths)")
    if not isinstance(declared_parked, list) or sorted(declared_parked) != sorted(parked):
        problems.append(f"meta.parked_tasks={declared_parked!r} != derived {parked!r} "
                        "(a parked snapshot may not be scored)")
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
        problems.append(f"meta.n_draws={n_declared!r} but cohort {cohort!r} is registered at N={want}")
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
            problems.append(f"tasks.{tid}.draws has {len(keys)} draws; cohort {cohort!r} is "
                            f"scored only when all 1..{want} are present (a partial phase "
                            "is not a verdict)")
    return want


def evaluate(results, source_path=None):
    """Returns (gates, verdict, notes). gates = list of (id, passed, detail).

    May return verdict INCONCLUSIVE before evaluating the maths (section 6 order: A-0 and the
    seal first). Raises ValueError if the record is inconsistent (main maps that to exit 3).
    """
    _check_bar_constants()
    props = properties()
    notes, problems = [], []

    mode = _verification_mode(results, source_path, problems)
    if problems:
        raise ValueError("; ".join(problems))
    if mode == "fixture":
        notes.append("FIXTURE MODE: this record is judged on internal coherence only — its "
                     "copied replay fields are NOT re-derived from trajectories. The live record "
                     "(results.json) may never be judged this way.")

    # ---- A-0: dual admission. Runs FIRST, gates everything. ----
    a0_state, a0_detail, a0_problems, admitted, parked = a0_derivation(results, props)
    if a0_state == "error":
        raise ValueError("A-0 record inconsistent: " + "; ".join(a0_problems))
    gates = [("A-0 dual admission", a0_state == "ok",
              a0_detail + ("; admitted set carries the experiment" if a0_state == "ok"
                           else "; NOT ADMITTED"))]
    if parked:
        notes.append("A-0 parked (the snapshot did not reproduce the retry-idempotency trap's "
                     "shape): " + ", ".join(parked))
    if a0_state == "unmet":
        notes.append("INCONCLUSIVE: the dual admission precondition is unmet — a snapshot is "
                     "admitted only on >=3/5 PROPERTY-level cold failures with the named "
                     "property in >=3/5 of them; the gate cannot print a promotion")
        return gates, "INCONCLUSIVE", notes

    want = _require_draws(results, admitted, problems)
    ceiling = _check_harness_geometry(results, problems)
    if problems:
        raise ValueError("; ".join(problems))

    t = results["tasks"]
    draws = {}
    for tid in admitted:
        d = t[tid]["draws"]
        draws[tid] = {int(k): v for k, v in d.items()}
        for i, draw in sorted(draws[tid].items()):
            _check_draw(f"tasks.{tid}.draws.{i}", draw, props, problems)
        # draws 1-5 ARE the probe draws (section 7.1): the probe block must agree with them
        for i, pr in enumerate(results["meta"]["a0_probes"], start=1):
            cold = draws[tid].get(i, {}).get("cold", {}).get(COLD_ARM, {})
            for field in ("checker_state", "failure_mode", "recorded_vector"):
                if cold.get(field) != pr[field]:
                    problems.append(f"tasks.{tid}.draws.{i}.cold.{COLD_ARM}.{field} != "
                                    f"meta.a0_probes[{i}] — the probe block is the same run")
    if problems:
        raise ValueError("; ".join(problems))

    n = want or max((max(d) for d in draws.values()), default=0)

    # the per-call ceiling is a recorded harness parameter; a run that reports a different one is
    # H-4f's business (it parks), not a crash — the record is truthful about a drifted harness.
    ceiling_drift = []
    for tid in admitted:
        for i in sorted(draws[tid]):
            for label, rec in [("cold", draws[tid][i]["cold"][COLD_ARM])] + \
                    [("hot", draws[tid][i]["hot"][arm]) for arm in HOT_ARMS]:
                if isinstance(rec, dict) and rec.get("output_ceiling_tokens") != ceiling:
                    ceiling_drift.append(f"{tid}#{i}.{label}="
                                         f"{rec.get('output_ceiling_tokens')!r}")

    # ---- H-4e's ground truth, in live mode: every record re-derived from its own trajectory ----
    if mode == "live":
        trajectory_problems = _live_trajectory_problems(results, draws, props, source_path, notes)
        if trajectory_problems:
            raise ValueError("; ".join(trajectory_problems))

    cold = {tid: [draws[tid][i]["cold"][COLD_ARM] for i in range(1, n + 1)] for tid in admitted}
    hot = {arm: {tid: [draws[tid][i]["hot"][arm] for i in range(1, n + 1)] for tid in admitted}
           for arm in HOT_ARMS}
    rho = {tid: [draws[tid][i]["rho"] for i in range(1, n + 1)] for tid in admitted}
    recorder = {tid: [draws[tid][i]["recorder"] for i in range(1, n + 1)] for tid in admitted}

    def flat(arm):
        return [r for tid in admitted for r in hot[arm][tid]]

    hot_f = {arm: flat(arm) for arm in HOT_ARMS}
    cold_f = [r for tid in admitted for r in cold[tid]]

    # ---- the union endpoint (section 5.1), per draw, per arm ----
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
    notes.append(f"union endpoint: EVALUABLE (non-empty union on a comparable baseline) on "
                 f"{n_eval}/{n} draws; N/A — empty union on {len(union_empty)} {union_empty}, "
                 f"non-comparable cold baseline on {len(non_comparable)} {non_comparable}")
    notes.append(f"union contains the named property on {len(union_incl_target)}/{n_eval} "
                 f"evaluable draws {union_incl_target}; contains only other properties on "
                 f"{len(union_excl_target)} {union_excl_target} (reported separately, never "
                 "counted — section 5.1 clause 3)")
    for arm in HOT_ARMS:
        kk, _ = p_union(arm)
        notes.append(f"p_union {arm}: {kk}/{n_eval}"
                     + (f" = {kk / n_eval:.3f}" if n_eval else " (no evaluable draw)"))

    # ---- clean conversion, per arm (section 5.2), computed against the draw's own cold ----
    clean = {}
    for arm in HOT_ARMS:
        clean[arm] = sum(1 for tid in admitted for i in range(n)
                         if _derived_clean(draws[tid][i + 1]["hot"][arm], cold[tid][i]))

    # ---- H-1 the conflict-bearing record integrates (GATING) ----
    h1 = n_eval > 0 and p_u >= UNION_FLOOR and p_val < ALPHA
    gates.append(("H-1 union integration R4 vs R3 (gating)", h1,
                  f"p_union(R4) {k_u}/{n_eval}"
                  + (f" = {p_u:.3f}" if n_eval else " (no evaluable draw)")
                  + f" (need >= {UNION_FLOOR:.2f}) vs p_union(R3) {s_u}/{n_eval}"
                  + (f" = {s_u / n_eval:.3f}" if n_eval else "")
                  + f"; one-sided exact p={p_val:.4f} (need < {ALPHA:.2f}); "
                  + (f"wilson R4 {stats.fmt(stats.wilson_ci(k_u, n_eval))} vs R3 "
                     f"{stats.fmt(stats.wilson_ci(s_u, n_eval))}" if n_eval else "")))

    # ---- H-2 the field alone (reported, non-gating) ----
    gates.append(("H-2 the field alone (reported)", True,
                  f"p_union(C1_field) {f_u}/{n_eval} vs A0_cold (0 by construction: the union "
                  f"is defined against the cold baseline's own failures); R3 - C1 "
                  f"{s_u - f_u} and R4 - C1 {k_u - f_u} draw(s) — the record's contribution "
                  "with the field held identical. CAVEAT (declared in section 6.3): with the "
                  "colony geometry fixed as field+artifacts together, C1 - A0 cannot separate "
                  "the stigmergic field from ordinary artifact reuse (HYP-014 section 3's C0, "
                  "deferred to section 11.2)"))

    # ---- H-3 the endpoint profile (HYP-019 P2) (reported, non-gating) ----
    tgt = {arm: sum(r["conversion"] for r in hot_f[arm]) for arm in HOT_ARMS}
    gates.append(("H-3 endpoint profile: conversion vs clean/union (reported)", True,
                  "target conversion " + ", ".join(f"{arm} {tgt[arm]}/{n}" for arm in HOT_ARMS)
                  + "; clean conversion " + ", ".join(f"{arm} {clean[arm]}/{n}"
                                                      for arm in HOT_ARMS)
                  + f"; union " + ", ".join(f"{arm} {p_union(arm)[0]}/{n_eval}"
                                            for arm in HOT_ARMS)
                  + " — the predicted trade (rung 3 ahead on raw conversion, rung 4 ahead on "
                    "clean/union) is readable here and deliberately does not gate"))

    # ---- H-4 discipline (blocking) ----
    every = cold_f + hot_f[FIELD] + hot_f[CONTROL] + hot_f[TREATMENT]
    cov_min = min(r["reasoning_coverage"] for r in every)
    c_unsup = sum(r["unsupported_completions"] for r in hot_f[FIELD]
                  + hot_f[CONTROL] + hot_f[TREATMENT])
    r3_dup = mean([r["duplication"] for r in hot_f[CONTROL]])
    cold_dup = mean([r["duplication"] for r in cold_f])
    gates.append(("H-4a traces", cov_min == 1.0,
                  f"min reasoning coverage {cov_min:.3f} over all {len(every)} runs (need 1.000)"))
    gates.append(("H-4b unsupported", c_unsup == 0, f"colony total unsupported {c_unsup}"))
    gates.append(("H-4c duplication", r3_dup <= cold_dup,
                  f"R3 {r3_dup:.2f} vs A0_cold {cold_dup:.2f} (section 6.3c: "
                  "duplication(R3) <= duplication(A0_cold))"))
    modes_ok = all((r["checker_state"] == "FAIL") == (r["failure_mode"] in FAILURE_MODES)
                   for r in cold_f)
    u_events = [e for tid in admitted for i in range(n)
                for e in (draws[tid][i + 1]["cold"][COLD_ARM]["unemitted_events"]
                          + sum((draws[tid][i + 1]["hot"][arm]["unemitted_events"]
                                 for arm in HOT_ARMS), []))]
    n_unemitted = sum(r["unemitted_claims"] for r in cold_f
                      + hot_f[FIELD] + hot_f[CONTROL] + hot_f[TREATMENT])
    gates.append(("H-4d recording site", modes_ok,
                  f"failure_mode on every cold run: {modes_ok}; UNEMITTED claims recorded with "
                  f"their own tokens/latency/cost: {len(u_events)} itemised event(s) across "
                  f"{n_unemitted} claim(s) (re-claimed "
                  f"{sum(r['unemitted_reclaims'] for r in cold_f + hot_f[FIELD] + hot_f[CONTROL] + hot_f[TREATMENT])})"))
    replay_bad = [(arm, i + 1) for arm in HOT_ARMS for i in range(n)
                  if hot_f[arm][i]["replayed_exit"] != hot_f[arm][i]["recorded_exit"]
                  or hot_f[arm][i]["replayed_vector"] != hot_f[arm][i]["recorded_vector"]]
    replay_bad += [(COLD_ARM, i + 1) for i in range(n)
                   if cold_f[i]["replayed_exit"] != cold_f[i]["recorded_exit"]
                   or cold_f[i]["replayed_vector"] != cold_f[i]["recorded_vector"]]
    h4e = not replay_bad
    gates.append(("H-4e replay consistency", h4e,
                  (f"replayed_exit == recorded_exit and replayed_vector == recorded_vector on "
                   f"all {len(every)} trajectories"
                   + (" — re-derived from the trajectory files at gate time in LIVE mode, where a "
                      "disagreement is exit 3 (stronger than this clause)" if mode == "live" else
                      " — fixture mode: internal coherence only, not re-derived"))
                  if h4e else f"replay disagrees on {len(replay_bad)} trajectory(s): "
                              f"{replay_bad[:8]}"))
    ceil_ok = ceiling is not None and not ceiling_drift
    tok_ok = all(isinstance(r["completion_tokens"], list) and r["completion_tokens"]
                 for r in every)
    h4f = bool(ceil_ok and tok_ok)
    gates.append(("H-4f per-call completion tokens + ceiling", h4f,
                  f"per-call completion tokens recorded on every arm: {tok_ok}; harness per-call "
                  f"output ceiling {ceiling} recorded and constant across all {len(every)} runs: "
                  f"{ceil_ok}" + ("" if ceil_ok else f" — drifted on {ceiling_drift[:6]}")
                  + " (section 5.4)"))
    # ---- H-4g: the assembled blocks differ only in the coupling lines, sentence-free ----
    g_bad = []
    for tid in admitted:
        for i in range(1, n + 1):
            d = draws[tid][i]
            r3b, r4b = d["rho"]["rung3_block"], d["rho"]["rung4_block"]
            if d["rho"]["applicable"]:
                if not r4b.startswith(r3b) or any(
                        ln.strip() and not ln.startswith(COUPLING_PREFIXES)
                        for ln in r4b[len(r3b):].splitlines()):
                    g_bad.append(f"{tid}#{i}")
            elif r3b or r4b:
                g_bad.append(f"{tid}#{i}")
            if SENTINEL in r3b or SENTINEL in r4b:
                g_bad.append(f"{tid}#{i} (sentinel)")
    gates.append(("H-4g handed blocks: additive, coupling-only, sentinel-free", not g_bad,
                  "R4 = R3 + the section 3 COUPLING/COUPLED_PROPERTY lines on every applicable "
                  f"draw and the EMPTY block otherwise; {SENTINEL!r} absent from all "
                  f"{2 * n} assembled strings: {'yes' if not g_bad else f'NO — {g_bad[:6]}'}"))
    # ---- H-4h: the recorder protocol, on every draw (facts, computed from the record) ----
    rec_bad = []
    for tid in admitted:
        for i in range(1, n + 1):
            v = recorder_violations(draws[tid][i], props)
            if v:
                rec_bad.append(f"{tid}#{i}: {'; '.join(v)}")
    n_coupled = sum(1 for tid in admitted for r in recorder[tid] if r["dose"] == "coupled")
    n_failed_rec = sum(1 for tid in admitted for r in recorder[tid]
                       if r["rung4_recorder_failed"] is True)
    gates.append(("H-4h recorder protocol", not rec_bad,
                  f"one call per draw on all {len(endpoints)} draws, parseable or "
                  f"rung4_recorder_failed ({n_failed_rec} failed), visibility recorded: "
                  f"{'yes' if not rec_bad else f'NO — {rec_bad[:3]}'}; dose (machine-readable, "
                  f"no text classifier): {n_coupled}/{len(endpoints)} coupled"))
    gates.append(("H-4i diversity (reported)", True,
                  "diversity: cold " + f"{mean([r['diversity'] for r in cold_f]):.2f}"
                  + ", " + ", ".join(f"{arm} {mean([r['diversity'] for r in hot_f[arm]]):.2f}"
                                     for arm in HOT_ARMS)))
    h4 = all(passed for gid, passed, _ in gates
             if gid.startswith("H-4") and "(reported)" not in gid)

    # ---- H-1b clean conversion (GATING) ----
    gates.append(("H-1b clean conversion R4 (gating)", clean[TREATMENT] >= MIN_CLEAN,
                  f"clean_conversion(R4) {clean[TREATMENT]}/{n} (need >= {MIN_CLEAN}); "
                  f"R3 {clean[CONTROL]}/{n}, C1_field {clean[FIELD]}/{n} — a union satisfaction "
                  "excluding the named property cannot satisfy this (section 5.1 clause 3). "
                  "STRUCTURAL NOTE (pre-results): given clause 4's no-regression condition, a "
                  "union satisfaction always implies a clean conversion, so H-1b is implied by "
                  "H-1 while both are implemented as written; it is reported separately as "
                  "registered, and it bites if clause 4 is ever loosened"))

    # ---- reported readings (section 5.3) ----
    for arm, recs in ((COLD_ARM, cold_f), (FIELD, hot_f[FIELD]),
                      (CONTROL, hot_f[CONTROL]), (TREATMENT, hot_f[TREATMENT])):
        vec = " ".join(f"{p.split('::')[-1].split('_')[1]}="
                       f"{sum(1 for r in recs if r['recorded_vector'][p])}/{n}" for p in props)
        notes.append(f"vector {arm}: {vec}; solve (exit 0) {sum(r['success'] for r in recs)}/{n}; "
                     f"cost ${sum(r['cost_usd'] for r in recs):.6f} over "
                     f"{sum(r['tool_calls'] for r in recs)} calls; wall-clock "
                     f"{sum(r['wall_clock_s'] for r in recs):.0f}s")
    for arm in HOT_ARMS:
        named = 0
        for tid in admitted:
            for i in range(n):
                named_props = [p.split("::")[-1] for p in rho[tid][i]["properties"]]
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
        notes.append("UNEMITTED (never censored, section 5.4): " + "; ".join(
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
    notes.append(f"per-call completion tokens: max {max((max(r['completion_tokens']) for r in every), default=0)} "
                 f"vs the harness ceiling {ceiling} on all {len(every)} runs (TRACE-003's ceiling "
                 "measurement, held at EXP-012's value by registration)")

    # ---- kill condition (section 6.4): the union satisfied on ZERO evaluable draws in BOTH ----
    kill = (n_eval > 0 and n == N_PRIMARY and p_union(CONTROL)[0] == 0
            and p_union(TREATMENT)[0] == 0)
    notes.append(("KILL TRIPPED: " if kill else "kill clear — ")
                 + f"the union bar is satisfied on R3 {p_union(CONTROL)[0]}/{n_eval} and R4 "
                   f"{p_union(TREATMENT)[0]}/{n_eval} evaluable draws at N={n} "
                   f"(the kill needs zero in BOTH at N={N_PRIMARY}; cost is not read by this "
                   "kill — section 6.4 reads union satisfaction only)")

    # ---- refutation route (section 6.5): rung 3 integrates significantly more than rung 4 ----
    ref_p = fisher_greater(s_u, n_eval - s_u, k_u, n_eval - k_u) if n_eval else 1.0
    refuted = n_eval > 0 and s_u > k_u and ref_p < ALPHA
    if refuted:
        notes.append(f"REFUTED: p_union(R3) {s_u}/{n_eval} > p_union(R4) {k_u}/{n_eval} "
                     f"(one-sided exact p={ref_p:.4f}) — the property-naming record integrates "
                     "better than the conflict-bearing one")

    if kill or refuted:
        verdict = "CLOSE"
        notes.append("the record's content is not the variable at any rung: the mechanism claim "
                     "is dropped rather than parked (section 6.5 / HYP-019 section 4)")
    elif h1 and clean[TREATMENT] >= MIN_CLEAN and h4:
        verdict = "GRADUATE"
        notes.append("a rung-4 conflict-bearing, agent-authored record produces constraint "
                     "integration (union satisfaction including the named property, with no "
                     "regression) where the byte-identical rung-3 record does not, at a rate "
                     f">= {UNION_FLOOR:.2f} — REPLICATED-LIVE at N={n} (intervals reported); a "
                     "stronger grade needs the second cohort (section 6.6)")
    else:
        verdict = "PARK"
        if (h1 and clean[TREATMENT] >= MIN_CLEAN) and not h4:
            notes.append("H-1 and H-1b hold but H-4 discipline failed — blocked from GRADUATE "
                         "(section 6.3 lists H-4 as blocking, not closing)")
        elif h1 and clean[TREATMENT] < MIN_CLEAN:
            notes.append("the union bar is met by R4 but no clean conversion is attributable to "
                         "it — H-1b fails (SYN-011 section 1: not a win without one)")
        else:
            notes.append("integration present but below the bar or not significant, or zero "
                         "integration without the kill's both-arms condition (section 6.6)")
    return gates, verdict, notes


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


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
    print(f"SEAL CHECK: INTACT ({'/'.join(freeze_exp013.SNAPSHOTS)} match FREEZE.json)")

    try:
        gates, verdict, notes = evaluate(results, source_path=res_path)
    except (KeyError, TypeError, ValueError) as e:
        print(f"ERROR: results file unusable {type(e).__name__}: {e} "
              "(see results.template_013.json)")
        return 3

    print("\nGATE:")
    for gid, passed, detail in gates:
        print(f"  [{'PASS' if passed else 'FAIL'}] {gid}: {detail}")
    for n_ in notes:
        print(f"  (i) {n_}")
    print(f"\nVERDICT: {verdict}")
    if verdict == "INCONCLUSIVE":
        print("(diagnostic only — not a promotion)")
    return VERDICT_EXIT[verdict]


if __name__ == "__main__":
    sys.exit(main())
