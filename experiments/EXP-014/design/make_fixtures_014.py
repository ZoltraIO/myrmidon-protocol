#!/usr/bin/env python3
"""make_fixtures_014.py — build EXP-014's gate fixtures (DESIGN ARTIFACT, $0.00).

Why this exists: a gate whose branches were pinned before the live run cannot be argued into a
different verdict afterwards (LAB_RULES section 9). EXP-014's fixtures are generated rather than
hand-typed because the scored unit is a DRAW (15 draws x 4 arms = 60 records per fixture), each
carrying a handed rung-3 block, a handed rung-4 block and an I-2 recorder block, and a hand-typed
fixture would drift from the schema the gate actually reads.

Every boundary case the registration names is here (brief section 10 item 3):

  * the three gating stages, in order. **E1 INSTRUMENT**: the calibration-only record where the
    recorder delivers 11/15 (`INSTRUMENT`, exit 5, no colony arms read at all) and the one where it
    delivers exactly 12/15 — the bar — which clears and is still NOT a verdict until the colony
    read exists. **E2 DELIVERY**: the E1-clearing record whose *evaluable denominator* is only
    7/10 delivered, and the denominator-below-power-floor case. **E3/E3b/E4**: section 6.3's
    clearing and just-missing cases (5/15 vs 0/15 clears; 4/15 vs 0/15 clears the exact test but
    not the 0.30 floor; 6/15 vs 1/15 and 8/15 vs 2/15 clear; 7/15 vs 2/15 is the near miss at
    p = 0.054), the E4 attribution pair (R4 == C1_field FAILS; R4 == C1_field + 1 passes);
  * the kill (section 6.6) and the refutation route (section 6.7);
  * section 6.1's dual-admission cases (shape unmet, COLLECTION-heavy, a passing baseline);
  * **a PASSING and a FAILING fixture for every blocking H-4' clause** (section 6.4-6.5). The
    GRADUATE fixtures ARE the passing side, and the verifier asserts they fail no H-4 clause; the
    failing side has one fixture per clause, each failing EXACTLY the clause it is named for —
    including H-4c-prime (a per-round duplication of 3 on a colony arm, out of geometry) and
    H-4e-prime in BOTH directions: a replay reading OUTSIDE the recorded set (FAIL) and a replay
    reading the OTHER member of a recorded reading set whose modal sample is the majority (PASS —
    this fixture would have REFUSED under EXP-013's exact-match clause, which is the whole lesson
    of Law 2), plus the handed-block clauses (an extra non-coupling line; a COUPLING payload that
    does not match the recorder's own hypothesis) and the recorder-protocol clauses (not invoked;
    a visibility window wider than the protocol; a retry spent although the first attempt parsed);
  * and the schema errors that must exit 3 rather than yield a verdict: a declared-admitted set
    that disagrees with the probes, a mode on a PASS run, a conversion that disagrees with the
    vector, a missing draw, an authored rho, a drifted R4 hash, drifted geometry, a drifted
    WORKER ceiling, a leaked sentinel, a null per-call token list, an UNEMITTED count with no
    itemised evidence, a per-round duplication list that does not match the round count, a
    per-round mean that disagrees with the scalar, a modal reading that is not in its own recorded
    set, a wrong sampling k, a null_dose draw whose handed blocks are NOT identical, more recorder
    attempts than the declared protocol allows, and — the E1 contract itself — a record where E1
    CLEARS but the colony read has not run.

Property ids come from the frozen spec through the gate's own `properties()` (one source of
truth), so a fixture cannot disagree with the checker that renders it.

  python3 experiments/EXP-014/design/make_fixtures_014.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[3]
EXP = LAB / "experiments" / "EXP-014"
FIXTURES = EXP / "fixtures"


def load_gate():
    spec = importlib.util.spec_from_file_location("benchmark_gate_014",
                                                 EXP / "benchmark_gate_014.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GATE = load_gate()
PROPS = list(GATE.properties())
CORE = GATE.CORE_PROPERTY
MIRROR = GATE.MIRROR_PROPERTY
OTHER = PROPS[4]
SPEC = GATE.SPEC_REL
WORKER_CEILING = GATE.WORKER_CEILING
RECORDER_CEILING = GATE.RECORDER_CEILING
K = GATE.READING_SET_K

# Per-arm cost profile, from EXP-012/013's measured means and the brief's section 9 estimate.
COST = {"A0_cold": 0.00212, "C1_field": 0.0082, "R3": 0.0082, "R4": 0.0082}
ROUNDS = {"A0_cold": 1, "C1_field": 2, "R3": 2, "R4": 2}
# Per-round duplication: the solo writes one file per round (0), a 3-worker colony re-absorbs one
# of its own three region files in round 2 (1). Both are inside the H-4c-prime bound of 2.
DUP_ROUNDS = {"A0_cold": [0], "C1_field": [0, 1], "R3": [0, 1], "R4": [0, 1]}
WALL = {"A0_cold": 60.0, "C1_field": 420.0, "R3": 430.0, "R4": 440.0}
CALLS = {"A0_cold": 2, "C1_field": 12, "R3": 12, "R4": 12}
DEFAULT_HYP = ("the transient and persistent refusal are one decision read from two sides, so "
               "absorbing the retry cannot be fixed without also surfacing the persistent case.")


def sha256_text(s):
    return "sha256:" + hashlib.sha256(s.encode()).hexdigest()


def r3_block(fails):
    """The rung-3 record: the checker's failing-property vector + the first assertion line."""
    if not fails:
        return ""
    props = "; ".join(f"{SPEC}::{p}" for p in fails)
    return (f"PROPERTY: {props}\n"
            "ASSERTION: E   AssertionError: transient refusal was not spooled exactly once")


def r4_block(base, hyp, coupled):
    """The rung-4 record: rung 3 PLUS the coupling lines (additive, brief section 3)."""
    if not base:
        return ""
    return base + f"\nCOUPLING: {hyp}\nCOUPLED_PROPERTY: {coupled or 'null'}"


def rec(arm, fails=(), mode=None, cost=None, state=None, dup_rounds=None, unsup=0, div=1,
        unem=0, unem_r=0, unem_events=None, replayed_exit=None, conversion=None, success=None,
        coverage=1.0, ceiling=None, calls=None, handed=None, reading_sets=None,
        replayed_vector=None):
    """One coherent draw record. `fails` = the properties the final state failed.

    state/mode/token/exit are DERIVED from `fails` unless a caller overrides them (the error
    fixtures deliberately build inconsistent records).
    """
    fails = set(fails)
    vec = {p: (p not in fails) for p in PROPS}
    if state is None:
        state = "FAIL" if fails else "PASS"
    if mode is None and state == "FAIL" and fails:
        mode = "PROPERTY"
    tok = {"PASS": "J01A3-PASS", "FAIL": "J01A3-FAIL", "CRASHED": None}[state]
    exit_code = {"PASS": 0, "FAIL": 1, "CRASHED": None}[state]
    if success is None:
        success = int(state == "PASS")
    if conversion is None:
        conversion = int(state in ("PASS", "FAIL") and vec[CORE])
    n_calls = calls if calls is not None else CALLS[arm]
    rounds = ROUNDS[arm]
    dpr = list(DUP_ROUNDS[arm]) if dup_rounds is None else list(dup_rounds)
    # A deterministic artifact: every property's reading set is the singleton it read, and the
    # recorded (modal) vector is that reading. Law 2's fixtures widen one of these on purpose.
    sets = {p: [vec[p]] for p in PROPS} if reading_sets is None else reading_sets
    disagree = {p: 0.0 for p in PROPS}
    for p in PROPS:
        disagree[p] = 0.0 if len(sets[p]) == 1 else round((len(sets[p]) - 1) / max(1, K), 3)
    out = {
        "checker_state": state,
        "checker_token": tok,
        "checker_exit": exit_code,
        "success": success,
        "conversion": conversion,
        "failure_mode": mode,
        "recorded_exit": exit_code,
        "recorded_vector": dict(vec),
        "replayed_exit": exit_code if replayed_exit is None else replayed_exit,
        "replayed_vector": dict(vec) if replayed_vector is None else dict(replayed_vector),
        "cost_usd": COST[arm] if cost is None else cost,
        "tool_calls": n_calls,
        "rounds": rounds,
        "wall_clock_s": WALL[arm],
        "useful_artifacts_per_s": round(1.0 / WALL[arm], 6),
        "reasoning_coverage": coverage,
        "duplication": sum(dpr) / len(dpr),
        "duplication_per_round": dpr,
        "unsupported_completions": unsup,
        "diversity": div,
        "unemitted_claims": unem,
        "unemitted_reclaims": unem_r,
        "completion_tokens": [180] * n_calls,
        "output_ceiling_tokens": WORKER_CEILING if ceiling is None else ceiling,
        "unemitted_events": ([{"tokens": 4000, "latency_s": 41.0, "cost_usd": 0.0021}] * unem
                             if unem_events is None else unem_events),
        "recorded_reading_sets": {p: list(sets[p]) for p in PROPS},
        "reading_disagreement_rate": dict(disagree),
        "reading_set_samples": K,
    }
    if arm != "A0_cold":
        out["handed_record_hash"] = handed
    return out


def collection_rec(arm):
    """A COLLECTION failure: token-verified FAIL, no per-property result rendered."""
    return rec(arm, fails=PROPS, mode="COLLECTION")


def recorder(fails, hyp=DEFAULT_HYP, coupled=MIRROR, invoked=True, parsed=True, seen=None,
             withheld=None, dose=None, attempts=None):
    """The I-2 recorder block (brief sections 3.1-3.2), defaulting to a nominal coupled reply.

    `coupled` is a BARE property name (or None) and is emitted in the record as a pytest node id,
    the same form the PROPERTY line uses. On an unparsed reply the block records the two-attempt
    ceiling-bound shape, `delivered_by` null and dose `null_dose`.
    """
    seen = list(GATE.RECORDER_SEES) if seen is None else seen
    withheld = list(GATE.RECORDER_WITHHELD) if withheld is None else withheld
    cp_id = f"{SPEC}::{coupled}" if coupled else None
    if attempts is None:
        if parsed:
            attempts = [{"parsed": True, "failure_class": None, "completion_tokens": 220,
                         "latency_s": 3.0, "cost_usd": 0.001}]
        else:
            attempts = [{"parsed": False, "failure_class": "ceiling_bound",
                         "completion_tokens": RECORDER_CEILING, "latency_s": 40.0,
                         "cost_usd": 0.002},
                        {"parsed": False, "failure_class": "no_json",
                         "completion_tokens": RECORDER_CEILING, "latency_s": 38.0,
                         "cost_usd": 0.002}]
    did_parse = any(a.get("parsed") for a in attempts)
    delivered_by = ("first" if attempts[0].get("parsed") is True
                    else ("retry" if len(attempts) >= 2 and attempts[1].get("parsed") is True
                          else None))
    if dose is None:
        if not did_parse:
            dose = "null_dose"
        elif coupled is not None and fails and f"{SPEC}::{coupled}" not in fails:
            dose = "coupled"
        else:
            dose = "uncoupled"
    return {"invoked": invoked, "attempts": attempts, "parsed": did_parse,
            "delivered_by": delivered_by, "rung4_recorder_failed": not did_parse,
            "causal_hypothesis": (hyp if did_parse else None),
            "coupled_property": (cp_id if did_parse else None), "dose": dose,
            "source_visibility": {"seen": seen, "withheld": withheld},
            "cost_usd": round(sum(float(a["cost_usd"]) for a in attempts), 9),
            "latency_s": round(sum(float(a["latency_s"]) for a in attempts), 9),
            "tool_calls": len(attempts),
            "completion_tokens": [int(a["completion_tokens"]) for a in attempts],
            "output_ceiling_tokens": RECORDER_CEILING}


def draw(i, cold, field, r3, r4, rec_block=None, mutate=None):
    """One draw: the cold source, the extracted rho (both handed blocks), the recorder, 3 arms."""
    fails = [p for p in PROPS if not cold["recorded_vector"][p]]
    applicable = cold["failure_mode"] == "PROPERTY"
    rb = rec_block if rec_block is not None else (
        recorder(set(fails)) if applicable else recorder(set(), coupled=None))
    if not applicable:
        b3 = b4 = ""
    else:
        b3 = r3_block(fails)
        b4 = b3 if rb["dose"] == "null_dose" else r4_block(
            b3, rb["causal_hypothesis"], rb["coupled_property"])
    d = {
        "rho": {"applicable": applicable,
                "properties": [f"{SPEC}::{p}" for p in fails] if applicable else [],
                "assertion": ("E   AssertionError: transient refusal was not spooled exactly once"
                              if applicable else ""),
                "sentinel_absent": True, "handed_record_hash": sha256_text(b3),
                "rung3_block": b3, "rung4_block": b4},
        "recorder": rb,
        "cold": {"A0_cold": cold},
        "hot": {"C1_field": dict(field, handed_record_hash=None),
                "R3": dict(r3, handed_record_hash=sha256_text(b3)),
                "R4": dict(r4, handed_record_hash=sha256_text(b4))},
    }
    if mutate is not None:
        mutate(d)
    return d


def probe(i, cold):
    return {"task": "J-01", "draw": i, "date": "2026-09-14",
            "checker_state": cold["checker_state"], "checker_token": cold["checker_token"],
            "checker_exit": cold["checker_exit"], "failure_mode": cold["failure_mode"],
            "recorded_vector": dict(cold["recorded_vector"]),
            "core_property_failed": not cold["recorded_vector"][CORE],
            "cost_usd": cold["cost_usd"], "tool_calls": cold["tool_calls"],
            "checker_tail": ("J01A3-FAIL FAILED check/spec_j1a3.py::"
                             "test_iii_transient_refusal_still_spools_once - As... | "
                             "1 failed, 4 passed in 10.62s")}


def build(n, cold_fails, hot_fails, cohort="primary", cold_override=None, rec_for=None,
          mutate=None, strip_hot=False):
    """A complete results file. hot_fails maps arm -> f(draw_index) -> the failing set.

    The A-0 probe block is DERIVED from draws 1-5's cold records (section 7.1), the derived
    cold_baseline / admitted / parked sets follow from it, and the harness geometry is the one the
    registration fixes (section 4.1/3.1) — a fixture cannot declare what its own records and the
    registration do not support.
    """
    cold_override = cold_override or {}
    rec_for = rec_for or {}
    draws = {}
    for i in range(1, n + 1):
        c = cold_override.get(i) or rec("A0_cold", fails=cold_fails(i))
        cfails = {p for p in PROPS if not c["recorded_vector"][p]}
        rb = rec_for.get(i)
        if rb is None:
            rb = (recorder(cfails) if c["failure_mode"] == "PROPERTY"
                  else recorder(set(), coupled=None))
        d = draw(i, c, rec("C1_field", fails=hot_fails["C1_field"](i)),
                 rec("R3", fails=hot_fails["R3"](i)),
                 rec("R4", fails=hot_fails["R4"](i)), rec_block=rb)
        if strip_hot:
            del d["hot"]
        draws[str(i)] = d
    probes = [probe(i, draws[str(i)]["cold"]["A0_cold"]) for i in range(1, 6)]
    pf = sum(1 for p in probes if p["failure_mode"] == "PROPERTY")
    cf = sum(1 for p in probes if p["failure_mode"] == "PROPERTY"
             and not p["recorded_vector"][CORE])
    baseline = ("FAIL" if (pf >= 3 and cf >= 3)
                else ("PASS" if pf < 3 else "SHAPE_UNMET"))
    admitted = ["J-01"] if baseline == "FAIL" else []
    res = {
        "_fixture": "EXP-014 gate fixture (generated by design/make_fixtures_014.py)",
        "meta": {
            "date": "2026-09-14", "model": "xiaomi/mimo-v2.5 (fixture)",
            "runner": "fixture (zero live calls)",
            "verification_mode": "fixture",
            "budget_per_attempt": {"max_cost_usd": 8.0, "max_tool_calls": 40},
            "stop_line_usd": 1.4, "cohort": cohort, "n_draws": n,
            "snapshot": "J-01/attempt-3", "core_property": CORE, "mirror_property": MIRROR,
            "cold_baseline": {"J-01": baseline}, "a0_probes": probes,
            "admitted_tasks": admitted, "parked_tasks": [] if admitted else ["J-01"],
            "cumulative_spend_usd": 0.0,
            "harness": {**GATE.GEOMETRY,
                        "worker_output_ceiling_tokens": WORKER_CEILING,
                        "recorder_output_ceiling_tokens": RECORDER_CEILING,
                        "recorder_retry_declared": 1,
                        "seeded_hill_identical_across_arms": True},
        },
        "tasks": {"J-01": {"draws": draws}},
    }
    if mutate is not None:
        mutate(res)
    return res


def core(i):
    return {CORE}


def no_fail(i):
    return set()


def write(name, res):
    FIXTURES.mkdir(parents=True, exist_ok=True)
    (FIXTURES / name).write_text(json.dumps(res, indent=1) + "\n")
    return name


def main():
    out = []

    # Every fixture's cold source fails the CORE AND one other property, and every arm fixes the
    # other property, so the union is non-empty (and therefore EVALUABLE) on all 15 draws while the
    # CORE's presence in it depends only on whether an arm fixed the CORE. That construction is
    # what makes the registered counts land on 15-draw denominators.
    def cold_fails(i):
        return {CORE, OTHER}

    def arm(k):
        """Fails only the CORE after draw k; passes everything (CORE included) up to k."""
        return lambda i: (no_fail(i) if i <= k else {CORE})

    # ================= STAGE 3 — CONTENT: the registered clearing / near-miss cases =============
    def unemitted(r):
        d = r["tasks"]["J-01"]["draws"]["2"]["hot"]["R4"]
        d["unemitted_claims"], d["unemitted_reclaims"] = 1, 1
        d["unemitted_events"] = [{"tokens": 4000, "latency_s": 41.0, "cost_usd": 0.0021}]

    out.append(write("results_fixture_graduate_union_5_of_15_vs_0.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)}, mutate=unemitted)))

    out.append(write("results_fixture_park_floor_union_4_of_15_vs_0.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(4)})))

    out.append(write("results_fixture_graduate_union_6_of_15_vs_1.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(1), "R4": arm(6)})))

    out.append(write("results_fixture_graduate_union_8_of_15_vs_2.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(2), "R4": arm(8)})))

    out.append(write("results_fixture_park_near_miss_union_7_of_15_vs_2.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(2), "R4": arm(7)})))

    out.append(write("results_fixture_park_union_both_arms_below_bar.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(2), "R4": arm(3)})))

    # ================= the E4 attribution pair (section 6.3) ====================================
    # R4 == C1_field: the no-record field arm matches the treatment, so the record is not the
    # variable -- E3 passes and E4 does not, and no content claim may be made.
    out.append(write("results_fixture_park_e4_field_matches_treatment.json", build(
        15, cold_fails, {"C1_field": arm(5), "R3": arm(0), "R4": arm(5)})))
    # the smallest passing margin: R4 == C1_field + 1, E4 holds strictly.
    out.append(write("results_fixture_graduate_e4_smallest_margin.json", build(
        15, cold_fails, {"C1_field": arm(4), "R3": arm(0), "R4": arm(5)})))

    # ================= CLOSE routes =============================================================
    out.append(write("results_fixture_close_kill_zero_union_both_arms.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(0)})))
    out.append(write("results_fixture_close_refutation.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(5), "R4": arm(0)})))

    # ================= INCONCLUSIVE routes ======================================================
    # the union is NEVER evaluable (no arm improves anything) -> the denominator is 0, below the
    # power floor: INCONCLUSIVE, never a vacuous PARK.
    out.append(write("results_fixture_inconclusive_union_never_evaluable.json", build(
        15, core, {"C1_field": core, "R3": core, "R4": core})))
    # 11 non-comparable cold baselines shrink the denominator to 4 -> INCONCLUSIVE.
    out.append(write("results_fixture_inconclusive_denominator_below_floor.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(4)},
        cold_override={i: collection_rec("A0_cold") for i in range(5, 16)})))

    # A-0 unmet: three routes, all INCONCLUSIVE (exit 4), never a promotion
    out.append(write("results_fixture_inconclusive_a0_shape.json", build(
        15, core, {"C1_field": core, "R3": core, "R4": core},
        cold_override={3: rec("A0_cold", fails={PROPS[3]}),
                       4: collection_rec("A0_cold"),
                       5: collection_rec("A0_cold")})))
    out.append(write("results_fixture_inconclusive_a0_collection.json", build(
        15, core, {"C1_field": core, "R3": core, "R4": core},
        cold_override={1: collection_rec("A0_cold"),
                       2: collection_rec("A0_cold"),
                       3: collection_rec("A0_cold")})))
    out.append(write("results_fixture_inconclusive_a0_pass.json", build(
        15, core, {"C1_field": core, "R3": core, "R4": core},
        cold_override={i: rec("A0_cold", fails=set()) for i in range(1, 6)})))

    # ================= STAGE 1 — E1 INSTRUMENT ==================================================
    # calibration-only: the recorder delivers 11/15 -> exit 5, the colony arms are never read.
    nulls = {6: recorder(set(), parsed=False), 7: recorder(set(), parsed=False),
             8: recorder(set(), parsed=False), 9: recorder(set(), parsed=False)}
    out.append(write("results_fixture_instrument_e1_11_of_15_calibration_only.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)}, rec_for=nulls,
        strip_hot=True)))
    # E1 clears at exactly 12/15 but the colony read has not run: an admission check, NOT a
    # verdict (pinned in the verifier's ERRORS block: exit 3, no verdict).
    three = {13: recorder(set(), parsed=False), 14: recorder(set(), parsed=False),
             15: recorder(set(), parsed=False)}
    out.append(write("results_fixture_admission_e1_clears_colony_unrun.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)}, rec_for=three,
        strip_hot=True)))
    # E1 at exactly the bar (strictly 12/15) with the full colony read -> the bar is clear, and the
    # content stage runs; E2 lands at exactly 0.800 too.
    out.append(write("results_fixture_graduate_e1_exactly_12_of_15.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)}, rec_for=three)))

    # ================= STAGE 2 — E2 DELIVERY ====================================================
    # E1 clears (12/15 overall) but the undelivered draws sit inside the evaluable denominator:
    # 5 non-comparable baselines leave 10 evaluable draws, of which 7 were delivered -> 0.700.
    out.append(write("results_fixture_inconclusive_e2_below_bar.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        cold_override={i: collection_rec("A0_cold") for i in range(11, 16)},
        rec_for={6: recorder(set(), parsed=False), 7: recorder(set(), parsed=False),
                 8: recorder(set(), parsed=False)})))

    # ================= H-4-e-prime, BOTH DIRECTIONS (Law 2) =====================================
    def reading_set_membership(r):
        """A genuinely stochastic property: the record's reading SET is {True, False}, its MODAL
        reading is the majority, and the fresh replay reads the minority member. Under EXP-013's
        exact-match clause this would have REFUSED the whole gate; under reading-set consistency it
        PASSES, which is the entire lesson of HYP-020 section 5 Law 2."""
        d = r["tasks"]["J-01"]["draws"]["2"]["hot"]["R4"]
        d["recorded_reading_sets"][PROPS[1]] = [True, False]
        d["reading_disagreement_rate"][PROPS[1]] = round(1 / K, 3)
        d["replayed_vector"][PROPS[1]] = False
    out.append(write("results_fixture_graduate_h4e_reading_set_membership.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=reading_set_membership)))

    def reading_outside_set(r):
        d = r["tasks"]["J-01"]["draws"]["3"]["hot"]["R4"]
        d["replayed_vector"][PROPS[1]] = False      # the set is the singleton [True]
    out.append(write("results_fixture_park_h4e_reading_outside_set.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=reading_outside_set)))

    def replay_exit_drift(r):
        r["tasks"]["J-01"]["draws"]["4"]["hot"]["R3"]["replayed_exit"] = 0
    out.append(write("results_fixture_park_h4e_replay_exit_drift.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=replay_exit_drift)))

    # ================= H-4' blocking clauses: one fixture each, failing EXACTLY its clause =======
    def h4a_coverage(r):
        r["tasks"]["J-01"]["draws"]["5"]["hot"]["R4"]["reasoning_coverage"] = 0.9
    out.append(write("results_fixture_park_h4a_coverage.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)}, mutate=h4a_coverage)))

    def h4b_unsupported(r):
        r["tasks"]["J-01"]["draws"]["5"]["hot"]["C1_field"]["unsupported_completions"] = 1
    out.append(write("results_fixture_park_h4b_unsupported.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=h4b_unsupported)))

    def h4c_dup_round(r):
        """The out-of-geometry round: 4 worker files, 1 unique -> duplication 3 > 2. This is the
        clause EXP-013 could never satisfy, now a satisfiable per-round bound that still FIRES."""
        d = r["tasks"]["J-01"]["draws"]["6"]["hot"]["R4"]
        d["duplication_per_round"] = [1, 3]
        d["duplication"] = 2.0
    out.append(write("results_fixture_park_h4c_dup_round_out_of_geometry.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)}, mutate=h4c_dup_round)))

    def h4d_mode_missing(r):
        d = r["tasks"]["J-01"]["draws"]["6"]
        d["cold"]["A0_cold"]["failure_mode"] = None
        d["rho"].update({"applicable": False, "properties": [], "assertion": "",
                         "rung3_block": "", "rung4_block": "",
                         "handed_record_hash": sha256_text("")})
        d["recorder"] = recorder(set(), coupled=None)
        for arm_ in ("R3", "R4"):
            d["hot"][arm_]["handed_record_hash"] = sha256_text("")
    out.append(write("results_fixture_park_h4d_mode_missing.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=h4d_mode_missing)))

    def h4f_worker_ceiling_drift(r):
        r["tasks"]["J-01"]["draws"]["9"]["hot"]["R3"]["output_ceiling_tokens"] = 8000
    out.append(write("results_fixture_park_h4f_worker_ceiling_drift.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=h4f_worker_ceiling_drift)))

    def h4f_recorder_ceiling_drift(r):
        r["tasks"]["J-01"]["draws"]["9"]["recorder"]["output_ceiling_tokens"] = 4000
    out.append(write("results_fixture_park_h4f_recorder_ceiling_drift.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=h4f_recorder_ceiling_drift)))

    def h4g_r4_extra_line(r):
        d = r["tasks"]["J-01"]["draws"]["4"]
        d["rho"]["rung4_block"] = d["rho"]["rung4_block"] + "\nHINT: try wrapping the accept."
        d["hot"]["R4"]["handed_record_hash"] = sha256_text(d["rho"]["rung4_block"])
    out.append(write("results_fixture_park_h4g_r4_extra_line.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=h4g_r4_extra_line)))

    def h4g_coupling_content_drift(r):
        """The handed COUPLING line does not carry the recorder's own hypothesis — the block is
        additive and coupling-only, but it is not faithful to the instrument that produced it."""
        d = r["tasks"]["J-01"]["draws"]["10"]
        base = d["rho"]["rung3_block"]
        d["rho"]["rung4_block"] = r4_block(base, "something the recorder never said",
                                           f"{SPEC}::{MIRROR}")
        d["hot"]["R4"]["handed_record_hash"] = sha256_text(d["rho"]["rung4_block"])
    out.append(write("results_fixture_park_h4g_coupling_content_drift.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=h4g_coupling_content_drift)))

    def h4h_not_invoked(r):
        r["tasks"]["J-01"]["draws"]["7"]["recorder"]["invoked"] = False
    out.append(write("results_fixture_park_h4h_recorder_not_invoked.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=h4h_not_invoked)))

    def h4h_visibility_wide(r):
        rb = r["tasks"]["J-01"]["draws"]["8"]["recorder"]
        rb["source_visibility"]["seen"] = list(rb["source_visibility"]["seen"]) + ["check/"]
    out.append(write("results_fixture_park_h4h_visibility_wide.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=h4h_visibility_wide)))

    def h4h_undo_retry(r):
        """A retry spent although the FIRST attempt parsed: the retry is not a rescue, it is a
        declared one-shot on parse failure (I-2)."""
        d = r["tasks"]["J-01"]["draws"]["11"]
        rb = d["recorder"]
        rb["attempts"] = rb["attempts"] + [{"parsed": True, "failure_class": None,
                                            "completion_tokens": 210, "latency_s": 3.0,
                                            "cost_usd": 0.001}]
        rb["tool_calls"] = 2
        rb["completion_tokens"] = [a["completion_tokens"] for a in rb["attempts"]]
        rb["cost_usd"] = round(sum(a["cost_usd"] for a in rb["attempts"]), 9)
        rb["latency_s"] = round(sum(a["latency_s"] for a in rb["attempts"]), 9)
    out.append(write("results_fixture_park_h4h_retry_after_parse.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)}, mutate=h4h_undo_retry)))

    # ================= schema errors: exit 3, never a verdict ===================================
    def base():
        return build(15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)})

    def declared_set(r):
        r["meta"]["admitted_tasks"] = []          # an admitted snapshot silently dropped
    out.append(write("results_fixture_error_declared_set.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)}, mutate=declared_set)))

    r = base()
    r["tasks"]["J-01"]["draws"]["4"]["hot"]["R4"]["failure_mode"] = "PROPERTY"
    out.append(write("results_fixture_error_mode_on_pass.json", r))

    r = base()
    r["tasks"]["J-01"]["draws"]["3"]["hot"]["R4"]["conversion"] = 0   # R4 fixes the CORE there
    out.append(write("results_fixture_error_conversion_disagrees.json", r))

    r = base()
    del r["tasks"]["J-01"]["draws"]["15"]
    out.append(write("results_fixture_error_incomplete_draws.json", r))

    r = base()
    r["tasks"]["J-01"]["draws"]["9"]["rho"]["properties"] = [f"{SPEC}::{MIRROR}"]
    out.append(write("results_fixture_error_rho_authored.json", r))

    r = base()
    r["tasks"]["J-01"]["draws"]["11"]["hot"]["R4"]["handed_record_hash"] = "sha256:" + "f" * 64
    out.append(write("results_fixture_error_r4_hash_drift.json", r))

    r = base()
    r["meta"]["harness"]["workers"] = 5
    out.append(write("results_fixture_error_geometry_drift.json", r))

    r = base()
    r["meta"]["harness"]["worker_output_ceiling_tokens"] = 8000
    out.append(write("results_fixture_error_worker_ceiling_drift.json", r))

    r = base()
    d = r["tasks"]["J-01"]["draws"]["12"]
    d["rho"]["rung4_block"] = d["rho"]["rung4_block"] + "\nASSERTION: Injected failure here"
    d["hot"]["R4"]["handed_record_hash"] = sha256_text(d["rho"]["rung4_block"])
    out.append(write("results_fixture_error_sentinel_leak.json", r))

    r = base()
    del r["tasks"]["J-01"]["draws"]["5"]["hot"]["R3"]["completion_tokens"]
    out.append(write("results_fixture_error_completion_tokens_missing.json", r))

    r = base()
    r["tasks"]["J-01"]["draws"]["6"]["hot"]["R4"]["unemitted_claims"] = 2  # no itemised evidence
    out.append(write("results_fixture_error_unemitted_count_mismatch.json", r))

    r = base()
    r["tasks"]["J-01"]["draws"]["7"]["hot"]["R4"]["duplication_per_round"] = [0, 1, 1]
    out.append(write("results_fixture_error_dup_round_length.json", r))

    r = base()
    r["tasks"]["J-01"]["draws"]["7"]["hot"]["R4"]["duplication"] = 0.0   # not the per-round mean
    out.append(write("results_fixture_error_dup_mean_disagrees.json", r))

    r = base()
    r["tasks"]["J-01"]["draws"]["8"]["hot"]["R3"]["recorded_vector"][PROPS[0]] = False
    out.append(write("results_fixture_error_modal_not_in_reading_set.json", r))

    r = base()
    r["tasks"]["J-01"]["draws"]["8"]["hot"]["R3"]["reading_set_samples"] = 1
    out.append(write("results_fixture_error_reading_set_samples.json", r))

    def null_dose_block_differs(r):
        """The ITT fallback is load-bearing: a null_dose draw must be handed the rung-3 block."""
        d = r["tasks"]["J-01"]["draws"]["13"]
        rb = recorder(set(), parsed=False)
        d["recorder"] = rb
        d["rho"]["rung4_block"] = r4_block(d["rho"]["rung3_block"], "a hypothesis with no emission",
                                           f"{SPEC}::{MIRROR}")
        d["hot"]["R4"]["handed_record_hash"] = sha256_text(d["rho"]["rung4_block"])
    out.append(write("results_fixture_error_null_dose_block_differs.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=null_dose_block_differs)))

    def three_attempts(r):
        rb = r["tasks"]["J-01"]["draws"]["9"]["recorder"]
        rb["attempts"] = rb["attempts"] * 3
        rb["tool_calls"] = 3
        rb["completion_tokens"] = [a["completion_tokens"] for a in rb["attempts"]]
    out.append(write("results_fixture_error_recorder_attempts_over_retry.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)}, mutate=three_attempts)))

    r = base()
    r["meta"]["a0_probes"][2]["checker_state"] = "PASS"
    out.append(write("results_fixture_error_probe_disagrees.json", r))

    print(f"wrote {len(out)} fixtures to {FIXTURES}")
    for name in out:
        print(f"  {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
