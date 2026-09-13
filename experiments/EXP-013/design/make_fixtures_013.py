#!/usr/bin/env python3
"""make_fixtures_013.py — build EXP-013's gate fixtures (DESIGN ARTIFACT, $0.00).

Why this exists: a gate whose branches were pinned before the live run cannot be argued into
a different verdict afterwards (LAB_RULES section 9). EXP-013's fixtures are generated rather
than hand-typed because the scored unit is a DRAW (15 draws x 4 arms = 60 records per fixture),
each carrying a handed rung-3 block, a handed rung-4 block and a recorder block, and a
hand-typed fixture would drift from the schema the gate actually reads.

Every boundary case the registration names is here:
  * brief section 6.3's clearing and just-missing cases (5/15 vs 0/15 clears; 4/15 vs 0/15 does
    not; 6/15 vs 1/15 and 8/15 vs 2/15 clear; 7/15 vs 2/15 is the near miss at p = 0.054);
  * the kill (section 6.4: the union satisfied on zero evaluable draws in BOTH rung arms at
    N = 15 -> CLOSE) and the case the kill must NOT fire on (no evaluable draw at all: the
    union bar was never measurable, so the vacuous reading is PARK, not a dropped claim);
  * the refutation route (section 6.5: rung 3 significantly ahead -> CLOSE);
  * section 6.1's dual-admission cases (shape unmet, COLLECTION-heavy, a ceiling baseline);
  * H-4's blocking clauses: replay disagreement, a missing failure_mode, a drifted per-call
    ceiling, an R4 block that differs from R3 in a line that is not a coupling line, a recorder
    that was not invoked and one whose visibility window is wider than the protocol;
  * and the schema errors that must exit 3 rather than yield a verdict (a declared-admitted set
    that disagrees with the probes, a mode on a PASS run, a conversion that disagrees with the
    vector, a missing draw, an authored rho, a drifted r4 hash, drifted geometry, a leaked
    sentinel, a null per-call token list, an UNEMITTED count with no itemised evidence, and — added
    with amendment-004 — the two CRASHED routes: the live void shape (no verdict token) and a
    CRASHED state beside a token. Both are schema errors, which is why a host-caused void on any
    arm voids the whole corpus's verdict rather than contributing a union satisfaction.

Property ids come from the frozen spec through the gate's own `properties()` (one source of
truth), so a fixture cannot disagree with the checker that renders it.

  python3 experiments/EXP-013/design/make_fixtures_013.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[3]
EXP = LAB / "experiments" / "EXP-013"
FIXTURES = EXP / "fixtures"


def load_gate():
    spec = importlib.util.spec_from_file_location("benchmark_gate_013",
                                                 EXP / "benchmark_gate_013.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GATE = load_gate()
PROPS = list(GATE.properties())
CORE = [p for p in PROPS if p.startswith("test_iii_")][0]
MIRROR = PROPS[3]                     # test_iv: the property the diagnostic called the mirror
SPEC = "check/spec_j1a2.py"
CEILING = 4000                        # the frozen plumbing's per-call worker output ceiling

# Per-arm cost profile, from EXP-012's measured means and the brief's section 9 estimate.
COST = {"A0_cold": 0.00212, "C1_field": 0.0082, "R3": 0.0082, "R4": 0.0082}
REC_COST = 0.001
ROUNDS = {"A0_cold": 1, "C1_field": 2, "R3": 2, "R4": 2}
WALL = {"A0_cold": 60.0, "C1_field": 420.0, "R3": 430.0, "R4": 440.0}
CALLS = {"A0_cold": 2, "C1_field": 12, "R3": 12, "R4": 12}


def sha256_text(s):
    return "sha256:" + hashlib.sha256(s.encode()).hexdigest()


def r3_block(fails):
    """The rung-3 record: the checker's failing-property vector + the first assertion line."""
    if not fails:
        return ""
    props = "; ".join(f"{SPEC}::{p}" for p in fails)
    return (f"PROPERTY: {props}\n"
            "ASSERTION: E   AssertionError: transient failure was not committed")


def r4_block(fails, hyp, coupled):
    """The rung-4 record: rung 3 PLUS the coupling lines (additive, brief section 3)."""
    base = r3_block(fails)
    if not base:
        return ""
    return base + f"\nCOUPLING: {hyp}\nCOUPLED_PROPERTY: {coupled or 'null'}"


def rec(arm, fails=(), mode=None, cost=None, state=None, dup=0, unsup=0, div=1,
        unem=0, unem_r=0, unem_events=None, replayed_exit=None, conversion=None,
        success=None, coverage=1.0, ceiling=CEILING, calls=None, handed=None):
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
    tok = {"PASS": "J01A2-PASS", "FAIL": "J01A2-FAIL", "CRASHED": None}[state]
    exit_code = {"PASS": 0, "FAIL": 1, "CRASHED": None}[state]
    if success is None:
        success = int(state == "PASS")
    if conversion is None:
        conversion = int(state in ("PASS", "FAIL") and vec[CORE])
    n_calls = calls if calls is not None else CALLS[arm]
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
        "replayed_vector": dict(vec),
        "cost_usd": COST[arm] if cost is None else cost,
        "tool_calls": n_calls,
        "rounds": ROUNDS[arm],
        "wall_clock_s": WALL[arm],
        "useful_artifacts_per_s": round(1.0 / WALL[arm], 6),
        "reasoning_coverage": coverage,
        "duplication": dup,
        "unsupported_completions": unsup,
        "diversity": div,
        "unemitted_claims": unem,
        "unemitted_reclaims": unem_r,
        "completion_tokens": [180] * n_calls,
        "output_ceiling_tokens": ceiling,
        "unemitted_events": [{"tokens": 4000, "latency_s": 41.0, "cost_usd": 0.0021}] * unem
        if unem_events is None else unem_events,
    }
    if arm != "A0_cold":
        out["handed_record_hash"] = handed
    return out


def collection_rec(arm):
    """A COLLECTION failure: token-verified FAIL, no per-property result rendered."""
    return rec(arm, fails=PROPS, mode="COLLECTION")


def recorder(fails, hyp="test_iii and test_iv move together: committing once on a transient "
                       "failure and still surfacing a persistent one are the same decision "
                       "read from two sides, so fixing one alone cannot hold.",
             coupled=MIRROR, invoked=True, tool_calls=1, parsed=True, failed=False,
             seen=None, withheld=None, dose=None):
    """The recorder block (brief section 3.1-3.2), defaulting to a nominal coupled reply.

    `coupled` is a BARE property name (or None) and is emitted in the record as a pytest node id,
    the same form the PROPERTY line uses -- the runner normalizes the recorder's reply, and the
    gate enforces one form rather than accepting two.
    """
    seen = list(GATE.RECORDER_SEES) if seen is None else seen
    withheld = list(GATE.RECORDER_WITHHELD) if withheld is None else withheld
    cp_id = f"{SPEC}::{coupled}" if coupled else None
    if dose is None:
        dose = ("coupled" if (parsed and coupled is not None and fails and coupled not in fails)
                else "uncoupled")
    return {"invoked": invoked, "parsed": parsed, "rung4_recorder_failed": failed,
            "causal_hypothesis": (hyp if parsed else None),
            "coupled_property": (cp_id if parsed else None), "dose": dose,
            "source_visibility": {"seen": seen, "withheld": withheld},
            "cost_usd": REC_COST, "latency_s": 3.0, "tool_calls": tool_calls,
            "completion_tokens": [220]}


def draw(i, cold, field, r3, r4, rec_block=None, mutate=None):
    """One draw: the cold source, the extracted rho (both handed blocks), the recorder, 3 arms."""
    fails = [p for p in PROPS if not cold["recorded_vector"][p]]
    applicable = cold["failure_mode"] == "PROPERTY"
    b3 = r3_block(fails) if applicable else ""
    h = "test_iii and test_iv are one decision read from two sides." if applicable else ""
    b4 = r4_block(fails, h, f"{SPEC}::{MIRROR}") if applicable else ""
    rb = rec_block if rec_block is not None else recorder(set(fails))
    d = {
        "rho": {"applicable": applicable,
                "properties": [f"{SPEC}::{p}" for p in fails] if applicable else [],
                "assertion": ("E   AssertionError: transient failure was not committed"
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
    return {"task": "J-01", "draw": i, "date": "2026-09-13",
            "checker_state": cold["checker_state"], "checker_token": cold["checker_token"],
            "checker_exit": cold["checker_exit"], "failure_mode": cold["failure_mode"],
            "recorded_vector": dict(cold["recorded_vector"]),
            "core_property_failed": not cold["recorded_vector"][CORE],
            "cost_usd": cold["cost_usd"], "tool_calls": cold["tool_calls"],
            "checker_tail": ("J01A2-FAIL FAILED check/spec_j1a2.py::test_iii_transient_failure_"
                             "still_commits_once - As... | 1 failed, 4 passed in 10.62s")}


def build(n, cold_fails, hot_fails, cohort="primary", cold_override=None,
          rec_for=None, mutate=None):
    """A complete results file. hot_fails maps arm -> f(draw_index) -> the failing set.

    The A-0 probe block is DERIVED from draws 1-5's cold records (section 7.1), the derived
    cold_baseline / admitted / parked sets follow from it, and the harness geometry is the one
    the registration fixes (section 4.1) -- a fixture cannot declare what its own records and
    the registration do not support.
    """
    cold_override = cold_override or {}
    rec_for = rec_for or {}
    draws = {}
    for i in range(1, n + 1):
        c = cold_override.get(i) or rec("A0_cold", fails=cold_fails(i))
        cfails = {p for p in PROPS if not c["recorded_vector"][p]}
        rb = rec_for.get(i)
        if rb is None:
            # a cold source that rendered no property-level failure hands the EMPTY record, so
            # its recorder names no coupling (there is no violated property to couple against)
            rb = (recorder(cfails) if c["failure_mode"] == "PROPERTY"
                  else recorder(set(), coupled=None))
        draws[str(i)] = draw(i, c, rec("C1_field", fails=hot_fails["C1_field"](i)),
                             rec("R3", fails=hot_fails["R3"](i)),
                             rec("R4", fails=hot_fails["R4"](i)), rec_block=rb)
    probes = [probe(i, draws[str(i)]["cold"]["A0_cold"]) for i in range(1, 6)]
    pf = sum(1 for p in probes if p["failure_mode"] == "PROPERTY")
    cf = sum(1 for p in probes if p["failure_mode"] == "PROPERTY"
             and not p["recorded_vector"][CORE])
    baseline = ("FAIL" if (pf >= 3 and cf >= 3)
                else ("PASS" if pf < 3 else "SHAPE_UNMET"))
    admitted = ["J-01"] if baseline == "FAIL" else []
    res = {
        "_fixture": "EXP-013 gate fixture (generated by design/make_fixtures_013.py)",
        "meta": {
            "date": "2026-09-13", "model": "xiaomi/mimo-v2.5 (fixture)",
            "runner": "fixture (zero live calls)",
            "verification_mode": "fixture",
            "budget_per_attempt": {"max_cost_usd": 8.0, "max_tool_calls": 40},
            "stop_line_usd": 1.4, "cohort": cohort, "n_draws": n,
            "snapshot": "J-01/attempt-2", "core_property": CORE,
            "cold_baseline": {"J-01": baseline}, "a0_probes": probes,
            "admitted_tasks": admitted, "parked_tasks": [] if admitted else ["J-01"],
            "cumulative_spend_usd": 0.0,
            "harness": {**GATE.GEOMETRY, "per_call_output_ceiling_tokens": CEILING,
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
    # Every fixture's cold source fails the target AND one other property, and every arm fixes
    # the other property, so the union is non-empty (and therefore EVALUABLE) on all 15 draws
    # while the target's presence in it depends only on whether an arm fixed the target. That
    # construction is what makes the registered counts land on 15-draw denominators.
    OTHER = PROPS[4]

    def cold_fails(i):
        return {CORE, OTHER}

    def arm(k):
        """Fails only the target after draw k; passes everything (target included) up to k."""
        return lambda i: (no_fail(i) if i <= k else {CORE})

    # --- 1. the clearing case: R4 5/15 vs R3 0/15 (floor 0.333, p=0.0211) -> GRADUATE.
    #        Also carries one itemised UNEMITTED claim, so H-4d's reporting path is exercised.
    def unemitted(r):
        d = r["tasks"]["J-01"]["draws"]["2"]["hot"]["R4"]
        d["unemitted_claims"], d["unemitted_reclaims"] = 1, 1
        d["unemitted_events"] = [{"tokens": 4000, "latency_s": 41.0, "cost_usd": 0.0021}]
    out.append(write("results_fixture_graduate_union_5_of_15_vs_0.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)}, mutate=unemitted)))

    # --- 2. 4/15 clears the exact test against 0/15 (p=0.0498) but FAILS the 0.30 floor -> PARK
    out.append(write("results_fixture_park_floor_union_4_of_15_vs_0.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(4)})))

    # --- 3. 6/15 vs a 1/15 control (floor + p=0.0400) -> GRADUATE
    out.append(write("results_fixture_graduate_union_6_of_15_vs_1.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(1), "R4": arm(6)})))

    # --- 4. control already 2/15: 8/15 is the clearing count (p=0.0251) -> GRADUATE
    out.append(write("results_fixture_graduate_union_8_of_15_vs_2.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(2), "R4": arm(8)})))

    # --- 5. NEAR MISS: 7/15 vs 2/15 -> p=0.054, does NOT clear -> PARK
    out.append(write("results_fixture_park_near_miss_union_7_of_15_vs_2.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(2), "R4": arm(7)})))

    # --- 6. integration present in both arms but the contrast is not significant -> PARK
    out.append(write("results_fixture_park_union_both_arms_below_bar.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(2), "R4": arm(3)})))

    # --- 7. the KILL (section 6.4): the union is non-empty on every draw but never contains the
    #        target and is satisfied by nobody, in either rung arm, at N=15 -> CLOSE.
    out.append(write("results_fixture_close_kill_zero_union_both_arms.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(0)})))

    # --- 8. the kill must NOT fire on a vacuous configuration: no arm improves anything, so the
    #        union is EMPTY on all 15 draws and the bar was never measurable -> PARK, and the
    #        notes must say the zero is vacuous rather than a finding.
    out.append(write("results_fixture_park_union_never_evaluable.json", build(
        15, core, {"C1_field": core, "R3": core, "R4": core})))

    # --- 9. the REFUTATION route (section 6.5): rung 3 integrates 5/15, rung 4 zero
    #        (p=0.0211) -> CLOSE
    out.append(write("results_fixture_close_refutation.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(5), "R4": arm(0)})))

    # --- 10. a NON-COMPARABLE cold baseline (COLLECTION at draw 6): that draw's labels are N/A,
    #         the denominator shrinks, the verdict stays PARK. The draw hands the EMPTY block to
    #         all three arms (the registered empty record) and its recorder names no coupling.
    coll = build(15, cold_fails, {"C1_field": arm(0), "R3": arm(2), "R4": arm(3)},
                 cold_override={6: collection_rec("A0_cold")})
    out.append(write("results_fixture_park_non_comparable_baseline.json", coll))

    # --- 11-13. A-0 unmet: three routes, all INCONCLUSIVE (exit 4), never a promotion
    shape = build(15, core, {"C1_field": core, "R3": core, "R4": core},
                  cold_override={3: rec("A0_cold", fails={PROPS[3]}),
                                 4: collection_rec("A0_cold"),
                                 5: collection_rec("A0_cold")})
    out.append(write("results_fixture_inconclusive_a0_shape.json", shape))

    coll_a0 = build(15, core, {"C1_field": core, "R3": core, "R4": core},
                    cold_override={1: collection_rec("A0_cold"),
                                   2: collection_rec("A0_cold"),
                                   3: collection_rec("A0_cold")})
    out.append(write("results_fixture_inconclusive_a0_collection.json", coll_a0))

    ctrl = build(15, core, {"C1_field": core, "R3": core, "R4": core},
                 cold_override={i: rec("A0_cold", fails=set()) for i in range(1, 6)})
    out.append(write("results_fixture_inconclusive_a0_pass.json", ctrl))

    # --- 14-18. H-4 is BLOCKING: the union bar holds, the discipline clause does not -> PARK
    def replay_mismatch(r):
        r["tasks"]["J-01"]["draws"]["3"]["hot"]["R4"]["replayed_exit"] = 1
    out.append(write("results_fixture_park_discipline_replay.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=replay_mismatch)))

    def mode_missing(r):
        d = r["tasks"]["J-01"]["draws"]["6"]
        d["cold"]["A0_cold"]["failure_mode"] = None
        d["rho"].update({"applicable": False, "properties": [], "assertion": "",
                         "rung3_block": "", "rung4_block": "",
                         "handed_record_hash": sha256_text("")})
        d["recorder"] = recorder(set(), coupled=None)
        for arm_ in ("R3", "R4"):
            d["hot"][arm_]["handed_record_hash"] = sha256_text("")
    out.append(write("results_fixture_park_h4d_mode_missing.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)}, mutate=mode_missing)))

    def ceiling_drift(r):
        r["tasks"]["J-01"]["draws"]["9"]["hot"]["R3"]["output_ceiling_tokens"] = 8000
    out.append(write("results_fixture_park_h4f_ceiling_drift.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=ceiling_drift)))

    def r4_extra_line(r):
        d = r["tasks"]["J-01"]["draws"]["4"]
        d["rho"]["rung4_block"] = d["rho"]["rung4_block"] + "\nHINT: try wrapping the commit."
        d["hot"]["R4"]["handed_record_hash"] = sha256_text(d["rho"]["rung4_block"])
    out.append(write("results_fixture_park_h4g_r4_extra_line.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=r4_extra_line)))

    def recorder_not_invoked(r):
        r["tasks"]["J-01"]["draws"]["7"]["recorder"]["invoked"] = False
    out.append(write("results_fixture_park_h4h_recorder_not_invoked.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=recorder_not_invoked)))

    def visibility_wide(r):
        rb = r["tasks"]["J-01"]["draws"]["8"]["recorder"]
        rb["source_visibility"]["seen"] = list(rb["source_visibility"]["seen"]) + ["check/"]
    out.append(write("results_fixture_park_h4h_visibility_wide.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
        mutate=visibility_wide)))

    # --- 19-28. schema errors: exit 3, never a verdict
    def base():
        return build(15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)})

    def declared_set(r):
        r["meta"]["admitted_tasks"] = []          # an admitted snapshot silently dropped
    out.append(write("results_fixture_error_declared_set.json",
                     build(15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)},
                           mutate=declared_set)))

    r = base()
    r["tasks"]["J-01"]["draws"]["4"]["hot"]["R4"]["failure_mode"] = "PROPERTY"
    out.append(write("results_fixture_error_mode_on_pass.json", r))   # a mode on a PASS run

    r = base()
    r["tasks"]["J-01"]["draws"]["3"]["hot"]["R4"]["conversion"] = 0   # R4 fixes the target there
    out.append(write("results_fixture_error_conversion_disagrees.json", r))

    r = base()
    del r["tasks"]["J-01"]["draws"]["15"]
    out.append(write("results_fixture_error_incomplete_draws.json", r))

    r = base()
    r["tasks"]["J-01"]["draws"]["9"]["rho"]["properties"] = [f"{SPEC}::{MIRROR}"]
    out.append(write("results_fixture_error_rho_authored.json", r))   # names a property it passed

    r = base()
    r["tasks"]["J-01"]["draws"]["11"]["hot"]["R4"]["handed_record_hash"] = "sha256:" + "f" * 64
    out.append(write("results_fixture_error_r4_hash_drift.json", r))

    r = base()
    r["meta"]["harness"]["workers"] = 5
    out.append(write("results_fixture_error_geometry_drift.json", r))

    r = base()
    d = r["tasks"]["J-01"]["draws"]["12"]
    d["rho"]["rung4_block"] = d["rho"]["rung4_block"] + "\nASSERTION: Injected failure here"
    d["hot"]["R4"]["handed_record_hash"] = sha256_text(d["rho"]["rung4_block"])
    out.append(write("results_fixture_error_sentinel_leak.json", r))

    r = base()
    del r["tasks"]["J-01"]["draws"]["5"]["hot"]["R3"]["completion_tokens"]
    out.append(write("results_fixture_error_completion_tokens_missing.json", r))

    r = base()
    d = r["tasks"]["J-01"]["draws"]["6"]["hot"]["R4"]
    d["unemitted_claims"] = 2       # a count with no itemised evidence
    out.append(write("results_fixture_error_unemitted_count_mismatch.json", r))

    # --- 29-30. the CRASHED routes (amendment-004, 2026-09-13): the gate's own CRASHED state is
    #        UNREACHABLE — every CRASHED record is a schema error, by two independent clauses — so
    #        a host-caused void on any arm (hot or cold) voids the WHOLE corpus's verdict (exit 3).
    #        Fixture 29 is the LIVE void shape exactly (`R3` d6: no verdict token, exit 1, the
    #        runner's vacuous ALL-TRUE vector, `failure_mode` null).
    def crashed_void(r):
        rec_ = r["tasks"]["J-01"]["draws"]["6"]["hot"]["R3"]
        rec_.update({"checker_state": "CRASHED", "checker_token": None, "checker_exit": 1,
                     "recorded_exit": 1, "replayed_exit": 1, "success": 0, "conversion": 0,
                     "failure_mode": None})
        rec_["recorded_vector"] = {p: True for p in PROPS}
        rec_["replayed_vector"] = dict(rec_["recorded_vector"])
    out.append(write("results_fixture_error_crashed_void_control.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)}, mutate=crashed_void)))

    def crashed_token(r):
        rec_ = r["tasks"]["J-01"]["draws"]["6"]["hot"]["R3"]
        rec_.update({"checker_state": "CRASHED", "checker_token": "J01A2-CRASH", "checker_exit": 1,
                     "recorded_exit": 1, "replayed_exit": 1, "success": 0, "conversion": 0,
                     "failure_mode": None})
        rec_["recorded_vector"] = {p: False for p in PROPS}
        rec_["replayed_vector"] = dict(rec_["recorded_vector"])
    out.append(write("results_fixture_error_crashed_token_contradiction.json", build(
        15, cold_fails, {"C1_field": arm(0), "R3": arm(0), "R4": arm(5)}, mutate=crashed_token)))

    print(f"wrote {len(out)} fixtures to {FIXTURES}")
    for name in out:
        print(f"  {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
