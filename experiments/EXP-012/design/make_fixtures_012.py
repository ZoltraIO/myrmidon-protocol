#!/usr/bin/env python3
"""make_fixtures_012.py — build EXP-012's gate fixtures (DESIGN ARTIFACT, $0.00).

Why this exists: a gate whose branches were pinned before the live run cannot be
argued into a different verdict afterwards (LAB_RULES section 9). EXP-012's
fixtures are generated rather than hand-typed because the scored unit is a DRAW
(15 draws x 4 arms = 60 records per fixture) and a hand-typed fixture would drift
from the schema the gate actually reads.

The fixtures are STATIC, committed JSON. This generator exists so they can be
regenerated and re-checked; `scripts/check_gate_012_fixtures.py` asserts every
fixture's verdict against a declared expectation.

Property ids come from the frozen spec through the gate's own `properties()`
(one source of truth), so a fixture cannot disagree with the checker that renders it.

  python3 experiments/EXP-012/design/make_fixtures_012.py
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[3]
EXP = LAB / "experiments" / "EXP-012"
FIXTURES = EXP / "fixtures"


def load_gate():
    spec = importlib.util.spec_from_file_location("benchmark_gate_012",
                                                  EXP / "benchmark_gate_012.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PROPS = list(load_gate().properties())
CORE = [p for p in PROPS if p.startswith("test_iii_")][0]
SPEC = "check/spec_j1a2.py"

# Per-arm cost profile: EXP-011's measured per-attempt means (brief section 9) -- the
# fixtures exercise the kill's cost-drift clause with the real spread, not a flat number.
COST = {"A_cold": 0.0025, "A_R1": 0.0013, "C_single_R1": 0.0022, "C_react_R1": 0.0024}
ROUNDS = {"A_cold": 1, "A_R1": 1, "C_single_R1": 1, "C_react_R1": 2}
WALL = {"A_cold": 60.0, "A_R1": 150.0, "C_single_R1": 420.0, "C_react_R1": 700.0}


def rec(arm, fails=(), mode=None, cost=None, state=None, dup=0, unsup=0, div=1,
        unem=0, unem_r=0, replayed_exit=None, conversion=None, success=None, coverage=1.0):
    """One coherent draw record. `fails` = the properties the final state failed.

    state/mode/token/exit are DERIVED from `fails` unless a caller overrides them (the
    error fixtures deliberately build inconsistent records).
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
    return {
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
        "tool_calls": 2 if arm == "A_cold" else 12,
        "rounds": ROUNDS[arm],
        "wall_clock_s": WALL[arm],
        "useful_artifacts_per_s": round(1.0 / WALL[arm], 6),
        "reasoning_coverage": coverage,
        "duplication": dup,
        "unsupported_completions": unsup,
        "diversity": div,
        "unemitted_claims": unem,
        "unemitted_reclaims": unem_r,
    }


def collection_rec(arm):
    """A COLLECTION failure: token-verified FAIL, no per-property result rendered.

    Nothing was rendered as passing, so the vector records every property failing -- which
    is also why such a run is never a rho source and never admits the snapshot.
    """
    return rec(arm, fails=PROPS, mode="COLLECTION")


def draw(i, cold, a_r1, c_single, c_react):
    h = f"sha256:{i:02d}" + "a" * 58
    rho = None
    if cold["failure_mode"] == "PROPERTY":
        rho = {"applicable": True,
               "properties": [f"{SPEC}::{p}" for p in PROPS
                              if not cold["recorded_vector"][p]],
               "assertion": "E   AssertionError: transient failure was not committed",
               "sentinel_absent": True, "handed_record_hash": h}
    else:
        rho = {"applicable": False, "properties": [], "assertion": "",
               "sentinel_absent": True, "handed_record_hash": h}
    return {"rho": rho, "cold": {"A_cold": cold},
            "hot": {"A_R1": dict(a_r1, handed_record_hash=h),
                    "C_single_R1": dict(c_single, handed_record_hash=h),
                    "C_react_R1": dict(c_react, handed_record_hash=h)}}


def probe(i, cold):
    return {"task": "J-01", "draw": i, "date": "2026-09-12",
            "checker_state": cold["checker_state"], "checker_token": cold["checker_token"],
            "checker_exit": cold["checker_exit"], "failure_mode": cold["failure_mode"],
            "recorded_vector": dict(cold["recorded_vector"]),
            "core_property_failed": not cold["recorded_vector"][CORE],
            "cost_usd": cold["cost_usd"], "tool_calls": cold["tool_calls"],
            "checker_tail": ("J01A2-FAIL FAILED check/spec_j1a2.py::test_iii_transient_failure_"
                             "still_commits_once - As... | 1 failed, 4 passed in 10.62s")}


def build(n, cold_fails, hot_fails, cohort="primary", cold_override=None, mutate=None):
    """A complete results file. hot_fails maps arm -> f(draw_index) -> the failing set.

    The A-0 probe block is DERIVED from draws 1-5's cold records (section 7.1: they are the
    same runs), and the derived cold_baseline / admitted / parked sets follow from it -- a
    fixture cannot declare a baseline its own probe records do not support.
    """
    cold_override = cold_override or {}
    draws = {}
    for i in range(1, n + 1):
        c = cold_override.get(i) or rec("A_cold", fails=cold_fails(i))
        draws[str(i)] = draw(i, c, rec("A_R1", fails=hot_fails["A_R1"](i)),
                             rec("C_single_R1", fails=hot_fails["C_single_R1"](i)),
                             rec("C_react_R1", fails=hot_fails["C_react_R1"](i)))
    probes = [probe(i, draws[str(i)]["cold"]["A_cold"]) for i in range(1, 6)]
    pf = sum(1 for p in probes if p["failure_mode"] == "PROPERTY")
    cf = sum(1 for p in probes if p["failure_mode"] == "PROPERTY"
             and not p["recorded_vector"][CORE])
    baseline = ("FAIL" if (pf >= 3 and cf >= 3)
                else ("PASS" if pf < 3 else "SHAPE_UNMET"))
    admitted = ["J-01"] if baseline == "FAIL" else []
    res = {
        "_fixture": "EXP-012 gate fixture (generated by design/make_fixtures_012.py)",
        "meta": {
            "date": "2026-09-12", "model": "xiaomi/mimo-v2.5 (fixture)",
            "runner": "fixture (zero live calls)",
            # issue-0002: a record must DECLARE live or fixture; a fixture declares itself here
            # and in the top-level `_fixture` marker, and carries no trajectory provenance.
            "verification_mode": "fixture",
            "budget_per_attempt": {"max_cost_usd": 8.0, "max_tool_calls": 40},
            "stop_line_usd": 1.4, "cohort": cohort, "n_draws": n,
            "snapshot": "J-01/attempt-2", "core_property": CORE,
            "cold_baseline": {"J-01": baseline}, "a0_probes": probes,
            "admitted_tasks": admitted, "parked_tasks": [] if admitted else ["J-01"],
            "cumulative_spend_usd": 0.0,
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
    lead = lambda i: (set() if i <= 5 else core(i))    # the colony converts draws 1-5

    # --- 1. the lead replicates: solo 0/15, colony 5/15 (p=0.0211, floor 0.333) -> GRADUATE
    out.append(write("results_fixture_graduate_core_conversion.json", build(
        15, core, {"A_R1": core, "C_single_R1": lead, "C_react_R1": core})))

    # --- 2. 4/15 clears the exact test against 0/15 (p=0.0498) and FAILS the 0.30 floor -> PARK
    out.append(write("results_fixture_park_floor_boundary.json", build(
        15, core, {"A_R1": core,
                   "C_single_R1": lambda i: (set() if i <= 4 else core(i)),
                   "C_react_R1": core})))

    # --- 3. the floor holds but the contrast is not significant (colony 5 vs solo 4) -> PARK
    out.append(write("results_fixture_park_significance.json", build(
        15, core, {"A_R1": lambda i: (set() if i <= 4 else core(i)),
                   "C_single_R1": lead, "C_react_R1": core})))

    # --- 4. zero conversion everywhere but the solo's cost moved 40 % -> the kill needs BOTH
    #        clauses, so this is PARK, not CLOSE
    def cost_moved(r):
        for d in r["tasks"]["J-01"]["draws"].values():
            d["hot"]["A_R1"]["cost_usd"] = 0.0035
    out.append(write("results_fixture_park_zero_conversion_no_kill.json", build(
        15, core, {"A_R1": core, "C_single_R1": core, "C_react_R1": core},
        mutate=cost_moved)))

    # --- 5. the reason still moves nothing for anyone (zero conversion + cost drift 4 %,
    #        the solo arm cheaper-or-equal to cold as EXP-011 measured it) -> CLOSE
    def no_price_move(r):
        for d in r["tasks"]["J-01"]["draws"].values():
            d["hot"]["A_R1"]["cost_usd"] = 0.0024
    out.append(write("results_fixture_close_kill.json", build(
        15, core, {"A_R1": core, "C_single_R1": core, "C_react_R1": core},
        mutate=no_price_move)))

    # --- 6. the solo converts what the colony does not (solo 5/15 vs colony 0/15, p=0.0211)
    #        -> CLOSE (the refutation route)
    out.append(write("results_fixture_close_refutation.json", build(
        15, core, {"A_R1": lambda i: (set() if i <= 5 else core(i)),
                   "C_single_R1": core, "C_react_R1": core})))

    # --- 7. H-1 would hold but one trajectory's replay disagrees (H-4e, blocking) -> PARK
    def replay_mismatch(r):
        r["tasks"]["J-01"]["draws"]["3"]["hot"]["C_single_R1"]["replayed_exit"] = 1
    out.append(write("results_fixture_park_discipline_replay.json", build(
        15, core, {"A_R1": core, "C_single_R1": lead, "C_react_R1": core},
        mutate=replay_mismatch)))

    # --- 8. H-1 would hold but a cold FAIL carried no failure_mode (H-4d) -> PARK.
    #        Draw 6 only, so the probe block (draws 1-5) stays consistent.
    def mode_missing(r):
        d = r["tasks"]["J-01"]["draws"]["6"]
        d["cold"]["A_cold"]["failure_mode"] = None
        d["rho"].update({"applicable": False, "properties": [], "assertion": ""})
    out.append(write("results_fixture_park_h4d_mode_missing.json", build(
        15, core, {"A_R1": core, "C_single_R1": lead, "C_react_R1": core},
        mutate=mode_missing)))

    # --- 9. the pre-authorized second cohort: 9/30 vs 0/30 clears the bar (p=0.0010,
    #        floor exactly 0.30) -> GRADUATE
    out.append(write("results_fixture_graduate_cohort2.json", build(
        30, core, {"A_R1": core,
                   "C_single_R1": lambda i: (set() if i <= 9 else core(i)),
                   "C_react_R1": core}, cohort="cohort2")))

    # --- 10-12. A-0 unmet: three routes, all INCONCLUSIVE (exit 4), never a promotion
    #   (a) >=3/5 PROPERTY-level but the core shape is absent from two of them
    shape = build(15, core, {"A_R1": core, "C_single_R1": core, "C_react_R1": core},
                  cold_override={3: rec("A_cold", fails={PROPS[3]}),
                                 4: collection_rec("A_cold"),
                                 5: collection_rec("A_cold")})
    out.append(write("results_fixture_inconclusive_a0_shape.json", shape))

    #   (b) COLLECTION failures do not count as PROPERTY-level cold failures
    coll = build(15, core, {"A_R1": core, "C_single_R1": core, "C_react_R1": core},
                 cold_override={1: collection_rec("A_cold"),
                                2: collection_rec("A_cold"),
                                3: collection_rec("A_cold")})
    out.append(write("results_fixture_inconclusive_a0_collection.json", coll))

    #   (c) a ceiling baseline: every probe PASSed, so the reason question is void
    ctrl = build(15, core, {"A_R1": core, "C_single_R1": core, "C_react_R1": core},
                 cold_override={i: rec("A_cold", fails=set()) for i in range(1, 6)})
    out.append(write("results_fixture_inconclusive_a0_pass.json", ctrl))

    # --- 13-18. schema errors: exit 3, never a verdict
    def base():
        return build(15, core, {"A_R1": core, "C_single_R1": lead, "C_react_R1": core})

    def declared_set(r):
        r["meta"]["admitted_tasks"] = []          # an admitted snapshot silently dropped
    out.append(write("results_fixture_error_declared_set.json",
                     build(15, core, {"A_R1": core, "C_single_R1": lead, "C_react_R1": core},
                           mutate=declared_set)))

    r = base()
    r["tasks"]["J-01"]["draws"]["4"]["hot"]["C_single_R1"]["failure_mode"] = "PROPERTY"
    out.append(write("results_fixture_error_mode_on_pass.json", r))   # a mode on a PASS run

    r = base()
    r["tasks"]["J-01"]["draws"]["7"]["hot"]["C_single_R1"]["conversion"] = 1
    out.append(write("results_fixture_error_conversion_disagrees.json", r))

    r = base()
    del r["tasks"]["J-01"]["draws"]["15"]
    out.append(write("results_fixture_error_incomplete_draws.json", r))

    r = base()
    r["tasks"]["J-01"]["draws"]["9"]["rho"]["properties"] = [f"{SPEC}::{PROPS[3]}"]
    out.append(write("results_fixture_error_rho_authored.json", r))   # names a property it passed

    r = base()
    r["tasks"]["J-01"]["draws"]["11"]["hot"]["C_react_R1"]["handed_record_hash"] = \
        "sha256:" + "f" * 64
    out.append(write("results_fixture_error_handed_record_drift.json", r))

    print(f"wrote {len(out)} fixtures to {FIXTURES}")
    for name in out:
        print(f"  {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
