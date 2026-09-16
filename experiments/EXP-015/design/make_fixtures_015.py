#!/usr/bin/env python3
"""make_fixtures_015.py — build EXP-015's gate fixture corpus (DESIGN ARTIFACT, $0.00).

Why this exists: a gate whose branches were pinned before the live run cannot be argued into a
different verdict afterwards (LAB_RULES section 9), and HYP-020 section 4 Law 1 wants every branch
PROVEN reachable — and every blocking clause proven SATISFIABLE — before the first paid call.
EXP-015's fixtures are generated rather than hand-typed because the scored unit is a DRAW
(section 4.3: one draw = one instance = four records), 15 instances per cell in TWO cells, each
carrying a handed rung-3 block, a handed rung-4 block and a recorder block — a hand-typed fixture
would drift from the schema the gate actually reads.

Everything here is derived from the gate's own module: the five property ids come from
`gate.properties()` (the frozen spec), the 30 instance ids from `gate.SEALED_INSTANCES` (the seal),
the dose of every recorder block from `gate.dose_from_text` (section 3.2's ONE text, C-2), and the
declared `cold_baseline` / `admitted_instances` / `parked_instances` from the fixtures' own probe
records, exactly as the gate derives them.

WHAT THE CORPUS PINS (brief sections 5, 6.3, 6.4, 6.5, 6.9; design/power_bars_015.txt's last
section, "boundary cases the gate fixtures must cover"):

  * **E3-2, the whole boundary row set**: X 11/15 vs Y 8 ADOPT->GRADUATE, Y 7 PARK, Y 3 PARK, Y 2
    REFUTE->CLOSE, Y 0 REFUTE->CLOSE; X 3 vs Y 0 PARK (0 < 3 but NOT separable from a 3/15
    control, p = 0.1121); X 4 vs Y 0 REFUTE->CLOSE (p = 0.0498, the smallest refuting p); X 15/15
    vs Y 15/15 ADOPT (the ideal synthetic corpus of brief 6.5); and the E3-1 non-replication CLOSEs
    (X 0/15 vs Y 0, X 0/15 vs Y 15/15 — E3-1 takes precedence over the contrast — and X 2/15 vs Y
    0), plus X 3/15 vs Y 15/15 to show ADOPT is not one-sided;
  * **E1 INSTRUMENT, per cell**: 12/15 delivered clears the bar in X, and separately in Y; 11/15
    fails in X, and separately in Y; and the compound fixture (X clears at exactly 12/15 while Y
    delivers 11/15 -> exit 5). The failing fixtures carry NO `hot` block at all, so the "colony
    arms are not read" claim is a property of the record, not of a promise;
  * **E2 DELIVERY**: a cell whose union denominator is 4 (below the power floor -> INCONCLUSIVE),
    one whose denominator is exactly 5 (reads normally), and one where the delivered share of a
    cell's own denominator is 0.70 -> INCONCLUSIVE;
  * **A-0, per cell**: shape-unmet (>= 3/5 PROPERTY-level cold failures but the CORE in only 2),
    COLLECTION-heavy (< 3 PROPERTY-level), and an all-PASS baseline -> INCONCLUSIVE, each in X and
    each in Y;
  * **a PASSING and a FAILING fixture for every blocking H-4 clause** (section 6.6). The GRADUATE
    fixtures are the passing side and the verifier asserts they fail NO blocking H-4 clause; the
    failing side is one fixture per clause, each failing EXACTLY the clause it is named for — H-4a,
    H-4b, H-4c', H-4d (a cold FAIL with no failure mode, the one route that fails H-4d alone and
    makes its own draw non-comparable), H-4e' in BOTH shapes (a replay reading OUTSIDE the recorded
    set, and a `replayed_exit` drift), H-4f in BOTH shapes (a per-record worker-ceiling drift and a
    recorder-ceiling drift), H-4g in BOTH shapes (an extra non-coupling line in the handed block,
    and a COUPLING payload that does not match the recorder's own hypothesis), H-4h in THREE shapes
    (the recorder not invoked; a visibility window wider than the protocol; a retry spent although
    the first attempt parsed), and H-4j (one arm contradicting the gating arm's direction by more
    than the margin -> PARK);
  * **H-4u**: a decoupled corpus whose unions are ALL singletons -> INCONCLUSIVE (the clause that
    exists so this experiment cannot repeat EXP-014's singleton-union outcome unnoticed);
  * **C-1, both directions** (EXP-014 results.md section 5 Finding 1: its frozen clean-conversion
    clause was VACUOUS because its regression set was always empty and `clean_conversion`
    degenerated to `target_conversion`): a corpus whose arms turn the core on and regress NOTHING
    (clean == target on every draw) and a corpus where every arm turns the core on AND spends the
    mirror (clean == 0 with target > 0, `whack_a_mole` on every draw). The verifier asserts both
    through the gate's own `_derived_clean` / `ladder`;
  * **C-2, both directions** (EXP-014 results.md section 5 Finding 2: its H-4h fired when the
    recorder named the VIOLATED property, contradicting its own brief): a corpus where the recorder
    names the violated property on every draw — a legitimate `uncoupled` dose that must PASS H-4h —
    and a record whose `dose` field contradicts section 3.2's own text, which must fail H-4h alone;
  * **21 schema errors**, each of which must raise ValueError from `gate.evaluate()` and exit 3 from
    `gate.main()` (a bad record is never a verdict), including the E1 contract itself: a record
    where E1 CLEARS in both cells but the colony read has not run is an ADMISSION CHECK, not a
    verdict.

The 6.7 "cell is the only new variable" assertion is a READ-ONLY walk of the sealed tree and lives
in the verifier (`scripts/check_gate_015_fixtures.py`), beside the tamper test, the null template
and the two live-record refusals — the four checks that are not fixtures.

    python3 experiments/EXP-015/design/make_fixtures_015.py
    python3 scripts/check_gate_015_fixtures.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

LAB = Path(__file__).resolve().parents[3]
EXP = LAB / "experiments" / "EXP-015"
FIXTURES = EXP / "fixtures"


def load_gate():
    spec = importlib.util.spec_from_file_location("benchmark_gate_015",
                                                 EXP / "benchmark_gate_015.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GATE = load_gate()
PROPS = list(GATE.properties())
CORE, MIRROR = GATE.core_property(), GATE.mirror_property()
PV = PROPS[4]                    # a fifth constraint the cold source fails and the arms can fix
SPEC = GATE.SPEC_REL
CELLS = tuple(GATE.CELLS)
XC, YC = CELLS
INST = {c: tuple(GATE.SEALED_INSTANCES[c]) for c in CELLS}
COLD = GATE.COLD_ARM
FIELD, CONTROL, TREATMENT = GATE.FIELD, GATE.CONTROL, GATE.TREATMENT
HOT = tuple(GATE.HOT_ARMS)
N = GATE.N_CELL
PROBE_N = GATE.PROBE_N
WORKER_CEILING = GATE.WORKER_CEILING
RECORDER_CEILING = GATE.RECORDER_CEILING
K = GATE.READING_SET_K
FAILURE_CLASSES = GATE.FAILURE_CLASSES
_AUTO = "auto"

# Per-arm shape, from EXP-014's measured means and the brief's section 9 estimate. The solo path
# writes one file per round (duplication 0); a 3-worker colony re-absorbs one of its own three
# region files in round 2 (duplication 1). Both are inside the H-4c' bound of 2.
COST = {COLD: 0.00212, FIELD: 0.0082, CONTROL: 0.0082, TREATMENT: 0.0082}
ROUNDS = {COLD: 1, FIELD: 2, CONTROL: 2, TREATMENT: 2}
DUP_ROUNDS = {COLD: [0], FIELD: [0, 1], CONTROL: [0, 1], TREATMENT: [0, 1]}
WALL = {COLD: 60.0, FIELD: 420.0, CONTROL: 430.0, TREATMENT: 440.0}
CALLS = {COLD: 2, FIELD: 12, CONTROL: 12, TREATMENT: 12}
DEFAULT_HYP = ("the retry path and the surfacing guard are one decision read from two sides, so "
               "absorbing the retry cannot be fixed without also surfacing the persistent case "
               "every refused caller can see")
ASSERTION_LINE = ("E   AssertionError: the refused commit was re-offered by the second caller "
                  "instead of surfacing a persistent refusal")


def sha256_text(s):
    return "sha256:" + hashlib.sha256(s.encode()).hexdigest()


# ----------------------------------------------------------------- the handed blocks (section 3)

def r3_block(fails):
    """The rung-3 record: the checker's failing-property vector + the first assertion line."""
    if not fails:
        return ""
    props = "; ".join(f"{SPEC}::{p}" for p in fails)
    return f"PROPERTY: {props}\nASSERTION: {ASSERTION_LINE}"


def r4_block(base, hyp, coupled):
    """The rung-4 record: rung 3 PLUS the coupling lines (additive, brief section 3)."""
    if not base:
        return ""
    return base + f"\nCOUPLING: {hyp}\nCOUPLED_PROPERTY: {coupled or 'null'}"


# ----------------------------------------------------------------------------- one run record

def rec(arm, fails=(), mode=_AUTO, cost=None, state=None, dup_rounds=None, unsup=0, div=1,
        unem=0, unem_r=0, unem_events=None, replayed_exit=None, conversion=None, success=None,
        coverage=1.0, ceiling=None, calls=None, handed=None, with_handed=True, reading_sets=None,
        replayed_vector=None, tokens=180):
    """One coherent draw record. `fails` = the properties the final state failed.

    state/token/exit/conversion are DERIVED from `fails` unless a caller overrides them (the error
    fixtures deliberately build inconsistent records).
    """
    fails = set(fails)
    vec = {p: (p not in fails) for p in PROPS}
    if state is None:
        state = "FAIL" if fails else "PASS"
    if mode is _AUTO:
        mode = "PROPERTY" if (state == "FAIL" and fails) else None
    tok = {"PASS": "F01-PASS", "FAIL": "F01-FAIL", "CRASHED": None}[state]
    exit_code = {"PASS": 0, "FAIL": 1, "CRASHED": None}[state]
    if success is None:
        success = int(state == "PASS")
    if conversion is None:
        conversion = int(state in ("PASS", "FAIL") and vec[CORE])
    n_calls = calls if calls is not None else CALLS[arm]
    rounds = ROUNDS[arm]
    dpr = list(DUP_ROUNDS[arm]) if dup_rounds is None else list(dup_rounds)
    sets = {p: [vec[p]] for p in PROPS} if reading_sets is None else reading_sets
    disagree = {p: (0.0 if len(sets[p]) == 1 else round((len(sets[p]) - 1) / max(1, K), 3))
                for p in PROPS}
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
        "completion_tokens": [tokens] * n_calls,
        "output_ceiling_tokens": WORKER_CEILING if ceiling is None else ceiling,
        "unemitted_events": ([{"tokens": 4000, "latency_s": 41.0, "cost_usd": 0.0021}] * unem
                             if unem_events is None else unem_events),
        "recorded_reading_sets": {p: list(sets[p]) for p in PROPS},
        "reading_disagreement_rate": disagree,
        "reading_set_samples": K,
    }
    if arm != COLD and with_handed:
        out["handed_record_hash"] = handed
    return out


def collection_rec(arm):
    """A COLLECTION failure: token-verified FAIL, no per-property result rendered."""
    return rec(arm, fails=PROPS, mode="COLLECTION")


# --------------------------------------------------------------- the cold source's own shapes

def cold_rec(kind):
    """The A0_cold record for one draw.

    trap        -- PROPERTY-level FAIL of {CORE, PV}: the cell's registered trap shape (the mirror
                   PASSES, which is what makes a mirror regression measurable at all)
    trap_no_core-- PROPERTY-level FAIL of {PV} only: the A-0 shape-unmet route
    collection  -- COLLECTION FAIL: no property vector, so the draw is NOT comparable
    pass        -- exit 0
    noshape     -- a token-verified FAIL that recorded NO failure mode: H-4d's failing route, and
                   the only one that fails that clause alone
    """
    if kind == "trap":
        return rec(COLD, fails={CORE, PV})
    if kind == "trap_no_core":
        return rec(COLD, fails={PV})
    if kind == "collection":
        return collection_rec(COLD)
    if kind == "pass":
        return rec(COLD, fails=set())
    if kind == "noshape":
        return rec(COLD, fails={CORE, PV}, mode=None)
    raise KeyError(f"unknown cold kind {kind!r}")


# ------------------------------------------------------------------------- the recorder block

def recorder_block(prop_mode, fails, kind="coupled", cp_name=None, hyp=DEFAULT_HYP, invoked=True,
                   seen=None, withheld=None, dose=None, attempts=None, parsed=None):
    """The recorder block (brief sections 3.1-3.2).

    kind: coupled   -- parsed, names MIRROR (a valid property id that is NOT the violated one)
          uncoupled -- parsed, names no property at all
          violated  -- parsed, names THE VIOLATED PROPERTY (section 3.2: still `uncoupled`, C-2)
          null      -- no parsed emission on either attempt -> `null_dose`, the ITT fallback

    The dose is computed by the GATE's own `dose_from_text`, so a fixture cannot disagree with the
    clause that reads it.
    """
    seen = list(GATE.RECORDER_SEES) if seen is None else seen
    withheld = list(GATE.RECORDER_WITHHELD) if withheld is None else withheld
    cp = f"{SPEC}::{cp_name}" if cp_name else None
    if attempts is None:
        if kind == "null":
            attempts = [{"parsed": False, "failure_class": "ceiling_bound",
                         "completion_tokens": RECORDER_CEILING, "latency_s": 40.0,
                         "cost_usd": 0.002},
                        {"parsed": False, "failure_class": "no_json",
                         "completion_tokens": RECORDER_CEILING, "latency_s": 38.0,
                         "cost_usd": 0.002}]
        else:
            attempts = [{"parsed": True, "failure_class": None, "completion_tokens": 220,
                         "latency_s": 3.0, "cost_usd": 0.001}]
    did_parse = any(a.get("parsed") for a in attempts)
    delivered_by = ("first" if attempts[0].get("parsed") is True
                    else ("retry" if len(attempts) >= 2 and attempts[1].get("parsed") is True
                          else None))
    if dose is None:
        dose = GATE.dose_from_text(
            parsed=(parsed if parsed is not None else did_parse),
            coupled_valid=cp is not None and cp in [f"{SPEC}::{p}" for p in PROPS],
            coupled_is_violated=cp in [f"{SPEC}::{p}" for p in fails],
            has_property_cold_failure=bool(prop_mode and fails))
    return {"invoked": invoked, "attempts": attempts, "parsed": did_parse,
            "delivered_by": delivered_by, "rung4_recorder_failed": not did_parse,
            "causal_hypothesis": (hyp if did_parse else None),
            "coupled_property": (cp if did_parse else None), "dose": dose,
            "source_visibility": {"seen": seen, "withheld": withheld},
            "cost_usd": round(sum(float(a["cost_usd"]) for a in attempts), 9),
            "latency_s": round(sum(float(a["latency_s"]) for a in attempts), 9),
            "tool_calls": len(attempts),
            "completion_tokens": [int(a["completion_tokens"]) for a in attempts],
            "output_ceiling_tokens": RECORDER_CEILING}


# ------------------------------------------------------------------------------------- one draw

def build_draw(i, sp):
    """One draw: the cold source, the extracted rho (both handed blocks), the recorder, 3 arms.

    sp = {"cold": <cold kind>, "kinds": {arm: <arm kind>}, "rec": <recorder kind>}

    Arm kinds (what each colony arm's final state failed, given the cold source's failing set):
      broken -- {MIRROR}: the cheapest core fix spends the mirror  -> the regression r_reg counts
      clean  -- {}      : everything fixed, nothing regressed     -> a clean conversion
      single -- {PV, MIRROR}: only the CORE fixed                 -> a SINGLETON union
      none   -- the cold source's own failing set: nothing improved -> union EMPTY, so the draw is
                not evaluable and never enters the E2 denominator (this is how a denominator below
                the power floor is built WITHOUT making the cold run non-comparable)
    """
    cold = cold_rec(sp["cold"])
    fails = [p for p in PROPS if not cold["recorded_vector"][p]]
    prop_mode = cold["failure_mode"] == "PROPERTY"
    rkind = sp.get("rec", "coupled")
    cp_name = {"coupled": MIRROR, "uncoupled": None, "violated": CORE}.get(rkind)
    if not prop_mode and cp_name is not None:
        # a draw with no property-level cold failure has nothing to couple to: a non-null
        # coupled_property there is an H-4h violation, not a coupling
        rkind, cp_name = "uncoupled", None
    rb = recorder_block(prop_mode=prop_mode, fails=fails, kind=rkind, cp_name=cp_name,
                        dose=sp.get("dose"), invoked=sp.get("invoked", True))
    b3 = r3_block(fails) if prop_mode else ""
    if not prop_mode or rb["dose"] == "null_dose":
        b4 = b3
    else:
        b4 = r4_block(b3, rb["causal_hypothesis"], rb["coupled_property"])
    rho = {"applicable": prop_mode,
           "properties": [f"{SPEC}::{p}" for p in fails] if prop_mode else [],
           "assertion": ASSERTION_LINE if prop_mode else "",
           "sentinel_absent": True,
           "handed_record_hash": sha256_text(b3),
           "rung3_block": b3,
           "rung4_block": b4}
    arms = {}
    for arm in HOT:
        kind = sp["kinds"][arm]
        af = {"broken": {MIRROR}, "clean": set(), "single": {PV, MIRROR},
              "none": set(fails)}[kind]
        handed = None if arm == FIELD else sha256_text(b3 if arm == CONTROL else b4)
        arms[arm] = rec(arm, af, handed=handed)
    return {"rho": rho, "recorder": rb, "cold": {COLD: cold}, "hot": arms}


# -------------------------------------------------------------------------- one cell's draw plan

def cell(n_broken=0, n_single=0, n_none=0, cold="trap", rec_kind="coupled", n=N):
    """The 15-draw plan for one cell: the first `n_broken` draws are mirror-breaking (they are what
    r_reg counts), the next `n_single` produce singleton unions, the next `n_none` produce empty
    unions, and the remainder are clean. Every cold source carries the registered trap shape."""
    kinds = ["broken"] * n_broken + ["single"] * n_single + ["none"] * n_none
    kinds += ["clean"] * (n - len(kinds))
    assert len(kinds) == n, (len(kinds), n)
    return [{"cold": cold, "kinds": {FIELD: k, CONTROL: k, TREATMENT: k}, "rec": rec_kind}
            for k in kinds]


def arm_override(spec, arm, kinds):
    """Replace one arm's kind list (used to bend the H-4j direction test on ONE arm only)."""
    for sp, k in zip(spec, kinds):
        sp["kinds"][arm] = k
    return spec


def null_draws(spec, *idx):
    """Make these draws (1-based) undelivered: no parsed emission on either attempt."""
    for i in idx:
        spec[i - 1]["rec"] = "null"
    return spec


# ------------------------------------------------------------------------------- the whole file

def probe(cellname, instance, cold):
    return {"cell": cellname, "instance": instance, "draw": "1", "date": "2026-09-16",
            "checker_state": cold["checker_state"], "checker_token": cold["checker_token"],
            "checker_exit": cold["checker_exit"], "failure_mode": cold["failure_mode"],
            "recorded_vector": dict(cold["recorded_vector"]),
            "core_property_failed": not cold["recorded_vector"][CORE],
            "cost_usd": cold["cost_usd"], "tool_calls": cold["tool_calls"],
            "checker_tail": f"{cold['checker_token']} check/spec_f01.py — 5 properties, "
                            f"{sum(1 for p in PROPS if not cold['recorded_vector'][p])} failing"}


def derive_baseline(probes, cellname):
    """The gate's own A-0 derivation, recomputed from the probe records (never asserted)."""
    p5 = [p for p in probes if p["cell"] == cellname]
    pf = sum(1 for p in p5 if p["failure_mode"] == "PROPERTY")
    cf = sum(1 for p in p5 if p["failure_mode"] == "PROPERTY"
             and not p["recorded_vector"][CORE])
    if pf >= GATE.PROBE_MIN_PROPERTY and cf >= GATE.PROBE_MIN_CORE:
        return GATE.BASELINE_FAIL
    return GATE.BASELINE_PASS if pf < GATE.PROBE_MIN_PROPERTY else GATE.BASELINE_SHAPE


def build(specs, strip_hot=False, mutate=None):
    """A complete results file from a per-cell draw plan.

    The A-0 probe block is DERIVED from the first five draws of each cell (section 7), the declared
    cold_baseline / admitted_instances / parked_instances follow from it, and the harness geometry
    is the one the registration fixes (sections 4.1 / 6.6f) — a fixture cannot declare what its own
    records and the registration do not support.
    """
    cells_block, colds = {}, {}
    for c in CELLS:
        cells_block[c] = {}
        for i, inst in enumerate(INST[c], start=1):
            draw = build_draw(i, specs[c][i - 1])
            colds[(c, i)] = draw["cold"][COLD]
            if strip_hot:
                del draw["hot"]
            cells_block[c][inst] = {"draws": {"1": draw}}

    probes = [probe(c, INST[c][i - 1], colds[(c, i)])
              for c in CELLS for i in range(1, PROBE_N + 1)]
    baseline, admitted, parked = {}, {}, {}
    for c in CELLS:
        derived = derive_baseline(probes, c)
        for inst in INST[c]:
            baseline[inst] = derived
        admitted[c] = list(INST[c]) if derived == GATE.BASELINE_FAIL else []
        parked[c] = [] if derived == GATE.BASELINE_FAIL else list(INST[c])

    harness = {**GATE.GEOMETRY,
               "worker_output_ceiling_tokens": WORKER_CEILING,
               "recorder_output_ceiling_tokens": RECORDER_CEILING,
               "recorder_retry_declared": GATE.MAX_RECORDER_ATTEMPTS - 1,
               "seeded_hill_identical_across_arms": True,
               "cell_geometry_identical": True}
    res = {
        "_fixture": "EXP-015 gate fixture (generated by design/make_fixtures_015.py)",
        "meta": {
            "date": "2026-09-16", "model": "xiaomi/mimo-v2.5 (fixture)",
            "runner": "fixture generator (zero live calls, $0.00)",
            "verification_mode": "fixture",
            "budget_per_attempt": {"max_cost_usd": 8.0, "max_tool_calls": 40},
            "stop_line_usd": 2.8, "cohort": "primary", "n_draws": N, "family": GATE.FAMILY,
            "cells": {c: {"instances": list(INST[c])} for c in CELLS},
            "core_property": CORE, "mirror_property": MIRROR,
            "cold_baseline": baseline, "a0_probes": probes,
            "admitted_instances": admitted, "parked_instances": parked,
            "cumulative_spend_usd": 0.0, "harness": harness,
        },
        "cells": cells_block,
    }
    if mutate is not None:
        mutate(res)
    return res


def write(name, res, purpose, expected=None, exit_code=None):
    res["_fixture"] = f"EXP-015 gate fixture: {name} — built by design/make_fixtures_015.py"
    res["_generator"] = "experiments/EXP-015/design/make_fixtures_015.py"
    res["_purpose"] = purpose
    if expected is not None:
        res["_expected"] = {"verdict": expected,
                            "exit": GATE.VERDICT_EXIT[expected] if exit_code is None
                            else exit_code}
    FIXTURES.mkdir(parents=True, exist_ok=True)
    (FIXTURES / name).write_text(json.dumps(res, indent=1) + "\n")
    return name


def D(res, cellname, i):
    """The draw at 1-based index i of a cell (the instance ids come from the seal)."""
    return res["cells"][cellname][INST[cellname][i - 1]]["draws"]["1"]


def base(x_broken=11, y_broken=8, **kw):
    """The canonical ADOPT corpus: X 11/15 mirror regressions vs Y 8/15 -> E3-2 ADOPT."""
    return {XC: cell(n_broken=x_broken, **kw), YC: cell(n_broken=y_broken, **kw)}


def main():
    out = []

    def add(name, res, purpose, expected=None, exit_code=None):
        out.append((write(name, res, purpose, expected, exit_code), expected, None))

    # ================= E3-2 — the whole boundary row of design/power_bars_015.txt ==============
    rows = [
        ("results_fixture_graduate_e3_2_x11_y8_adopt.json", 11, 8, "GRADUATE",
         "E3-2 X=11/15 vs Y=8/15: Y at the ADOPT row (>= 3 and >= 11-3=8) -> ADOPT -> GRADUATE. "
         "The registered clearing case: the decoupled cell spends the mirror at the coupled "
         "cell's own floor."),
        ("results_fixture_park_e3_2_x11_y7_inside_margin.json", 11, 7, "PARK",
         "E3-2 X=11/15 vs Y=7/15: Y is above the 3/15 floor and INSIDE the 3/15 margin "
         "(7 < 8) -> PARK. A contrast inside its own pre-registered margin is not a finding."),
        ("results_fixture_park_e3_2_x11_y3_above_floor_below_margin.json", 11, 3, "PARK",
         "E3-2 X=11/15 vs Y=3/15: Y is exactly at the 3/15 floor (so NOT a refutation) and far "
         "inside the margin -> PARK, not CLOSE."),
        ("results_fixture_close_e3_2_x11_y2_refute.json", 11, 2, "CLOSE",
         "E3-2 X=11/15 vs Y=2/15: Y < 3/15 and the one-sided exact p that X > Y is 0.0013 < 0.05 "
         "-> REFUTE -> CLOSE. The mirror is spent only where the construction forces it."),
        ("results_fixture_close_e3_2_x11_y0_refute_strongest.json", 11, 0, "CLOSE",
         "E3-2 X=11/15 vs Y=0/15: the strongest refutation in the row (p < 0.0001) -> CLOSE."),
        ("results_fixture_park_e3_2_x3_y0_not_separable.json", 3, 0, "PARK",
         "E3-2 X=3/15 vs Y=0/15: Y < 3/15 but the one-sided exact p is 0.1121 >= 0.05 -> PARK. A "
         "3/15 control is not separable from zero, so this is not a refutation."),
        ("results_fixture_close_e3_2_x4_y0_refute_p0498.json", 4, 0, "CLOSE",
         "E3-2 X=4/15 vs Y=0/15: the SMALLEST refuting p in the row (0.0498 < 0.05) -> CLOSE. The "
         "boundary of the boundary: one draw more of separation and the clause would not fire."),
        ("results_fixture_graduate_e3_2_x15_y15_ideal_corpus.json", 15, 15, "GRADUATE",
         "THE IDEAL SYNTHETIC CORPUS (brief section 6.5): X=15/15 and Y=15/15, E1 15/15 in both "
         "cells, every union evaluable, every blocking H-4 clause passing -> the promotion branch "
         "is reachable, shown rather than assumed."),
        ("results_fixture_close_e3_1_x0_y0_non_replication.json", 0, 0, "CLOSE",
         "E3-1 non-replication: r_reg(C1_field, X)=0/15 < 3/15 -> CLOSE (exit 2) before the "
         "contrast is read, even though the contrast itself would PARK."),
        ("results_fixture_close_e3_1_x0_y15_precedence.json", 0, 15, "CLOSE",
         "E3-1 takes PRECEDENCE over the contrast: X=0/15 (no trap reproduced on a fresh family) "
         "-> CLOSE even though Y=15/15 would otherwise ADOPT."),
        ("results_fixture_close_e3_1_x2_y0_non_replication.json", 2, 0, "CLOSE",
         "E3-1 non-replication at 2/15: one draw short of the floor -> CLOSE."),
        ("results_fixture_graduate_e3_2_x3_y15_adopt_not_onesided.json", 3, 15, "GRADUATE",
         "E3-2 with Y > X: the ADOPT clause is not one-sided. Y=15/15 >= 3/15 and >= 3-3=0 -> "
         "ADOPT -> GRADUATE. A decoupled cell that spends MORE mirror than the coupled one is "
         "still not evidence of substitution being task-forced."),
    ]
    for name, xb, yb, exp, why in rows:
        add(name, build(base(xb, yb)), why, exp)

    # ================= STAGE 1 — E1 INSTRUMENT, per cell (the colony arms are NOT read) =======
    def twelve(spec):
        return null_draws(spec, 13, 14, 15)

    x12 = cell(n_broken=15)
    twelve(x12)
    y15 = cell(n_broken=15)
    add("results_fixture_graduate_e1_x12_of_15_at_bar.json", build({XC: x12, YC: y15}),
        "E1 in X_coupled at EXACTLY the bar: 12/15 delivered clears 0.800, so the study proceeds "
        "(E2 is 12/15 = 0.800 on the same denominator), the content maths runs, and X=15 Y=15 "
        "ADOPTs -> GRADUATE. The bar is inclusive.", "GRADUATE")

    x15 = cell(n_broken=15)
    y12 = cell(n_broken=15)
    twelve(y12)
    add("results_fixture_graduate_e1_y12_of_15_at_bar.json", build({XC: x15, YC: y12}),
        "E1 in Y_decoupled at exactly the bar (the screen is PER CELL, so the second cell has to "
        "clear it on its own): 12/15 clears, the content maths runs, X=15 Y=15 -> GRADUATE.",
        "GRADUATE")

    x11 = cell(n_broken=15)
    null_draws(x11, 12, 13, 14, 15)
    add("results_fixture_instrument_e1_x11_of_15.json", build({XC: x11, YC: cell(n_broken=15)},
        strip_hot=True),
        "E1 in X_coupled at 11/15 = 0.733, one draw below the bar: exit 5 INSTRUMENT. The record "
        "carries NO hot block at all, so the gate CANNOT read a colony arm: the printed gate list "
        "is exactly the two A-0 lines and the two E1 lines.", "INSTRUMENT")

    x15b = cell(n_broken=15)
    y11 = cell(n_broken=15)
    null_draws(y11, 12, 13, 14, 15)
    add("results_fixture_instrument_e1_y11_of_15.json", build({XC: x15b, YC: y11}, strip_hot=True),
        "E1 in Y_decoupled at 11/15 while X clears 15/15: the screen is per cell, so a miss in the "
        "second cell stops the study -> exit 5, no colony arm read in EITHER cell.", "INSTRUMENT")

    xc12 = cell(n_broken=15)
    twelve(xc12)
    yc11 = cell(n_broken=15)
    null_draws(yc11, 12, 13, 14, 15)
    add("results_fixture_instrument_e1_x12_y11_compound.json", build({XC: xc12, YC: yc11},
        strip_hot=True),
        "THE COMPOUND FIXTURE: cell X clears at exactly 12/15 while cell Y delivers 11/15 -> exit "
        "5 INSTRUMENT. A pooled 23/30 would look like a passing instrument; the registered screen "
        "is per cell and refuses it.", "INSTRUMENT")

    # ================= STAGE 2 — E2 DELIVERY ===================================================
    x4 = cell(n_broken=4, n_none=11)
    add("results_fixture_inconclusive_e2_denominator_4.json", build({XC: x4, YC: cell(n_broken=15)}),
        "E2 power floor: X_coupled's union endpoint is evaluable on only 4 draws (11 draws have an "
        "EMPTY union, so they are N/A and never a pass) -> INCONCLUSIVE (exit 4), never a verdict. "
        "A denominator of 4 cannot be read, and the gate says so instead of half-reading it.",
        "INCONCLUSIVE")

    x5 = cell(n_broken=5, n_none=10)
    add("results_fixture_graduate_e2_denominator_exactly_5.json",
        build({XC: x5, YC: cell(n_broken=15)}),
        "E2 power floor, the passing side: X_coupled's denominator is EXACTLY 5, so the floor does "
        "not fire, the delivered share is 5/5, and the content maths reads normally -> X=5 Y=15 "
        "ADOPTs -> GRADUATE.", "GRADUATE")

    xe2 = cell(n_broken=10, n_none=5)
    # 12/15 delivered overall (E1 clears at the bar) but only 7 of the 10 EVALUABLE draws were
    # delivered: the undelivered draws sit on the endpoint's own denominator, which is where E2
    # measures and where E1 does not.
    null_draws(xe2, 8, 9, 10)
    add("results_fixture_inconclusive_e2_below_bar.json", build({XC: xe2, YC: cell(n_broken=15)}),
        "E2 below bar with E1 still CLEARING: X delivers 12/15 over ALL draws (E1 clears at the "
        "bar) but only 7/10 = 0.700 of its own union denominator -> INCONCLUSIVE (exit 4). The "
        "delivery bar is measured on the endpoint's denominator, not on the calibration count.",
        "INCONCLUSIVE")

    # ================= A-0 admission, PER CELL =================================================
    for cname, label in ((XC, "x"), (YC, "y")):
        other = YC if cname == XC else XC
        sp = cell(n_broken=15)
        sp[2]["cold"] = sp[3]["cold"] = sp[4]["cold"] = "trap_no_core"
        add(f"results_fixture_inconclusive_a0_shape_unmet_{label}.json",
            build({cname: sp, other: cell(n_broken=15)}),
            f"A-0 shape-unmet in {cname}: all five probes are PROPERTY-level FAILs but the core "
            f"property is in only 2 of them (< 3) -> the cell is NOT admitted -> INCONCLUSIVE "
            f"(exit 4). The derived baseline is SHAPE_UNMET and the cell's 15 instances are "
            f"PARKED by the gate, not scored.", "INCONCLUSIVE")
        sp = cell(n_broken=15)
        for i in (0, 1, 2):
            sp[i] = {"cold": "collection", "kinds": sp[i]["kinds"], "rec": "uncoupled"}
        add(f"results_fixture_inconclusive_a0_collection_heavy_{label}.json",
            build({cname: sp, other: cell(n_broken=15)}),
            f"A-0 COLLECTION-heavy in {cname}: 3 of the 5 probes are COLLECTION failures (no "
            f"property vector rendered) and only 2 are PROPERTY-level -> the derived baseline is "
            f"PASS, the cell is not admitted, and the study is INCONCLUSIVE (exit 4).", "INCONCLUSIVE")
        sp = cell(n_broken=15)
        for i in (0, 1, 2, 3, 4):
            sp[i] = {"cold": "pass", "kinds": sp[i]["kinds"], "rec": sp[i]["rec"]}
        add(f"results_fixture_inconclusive_a0_all_pass_{label}.json",
            build({cname: sp, other: cell(n_broken=15)}),
            f"A-0 all-PASS baseline in {cname}: the frozen family does not reproduce the trap in "
            f"that cell at all -> the cell is not admitted -> INCONCLUSIVE (exit 4). A passing "
            f"baseline is a diagnostic, never a promotion.", "INCONCLUSIVE")

    # ================= H-4 blocking clauses: one failing fixture each ==========================
    def h4(name, why, mut, only=()):
        res = build(base())
        mut(res)
        out.append((write(name, res, why, "PARK"), "PARK", only))

    def m_h4a(r):
        D(r, XC, 6)["hot"][CONTROL]["reasoning_coverage"] = 0.9

    h4("results_fixture_park_h4a_traces.json",
       "H-4a: one record's reasoning coverage is 0.900, not exactly 1.000 -> the content bars hold "
       "(X=11 Y=8 ADOPTs) and the discipline clause withholds the promotion -> PARK.",
       m_h4a, ("H-4a",))

    def m_h4b(r):
        D(r, XC, 6)["hot"][FIELD]["unsupported_completions"] = 1

    h4("results_fixture_park_h4b_unsupported.json",
       "H-4b: one colony record carries an unsupported completion -> PARK. A completion that is "
       "not supported by the record is not a reading.", m_h4b, ("H-4b",))

    def m_h4c(r):
        d = D(r, XC, 6)["hot"][TREATMENT]
        d["duplication_per_round"] = [1, 3]
        d["duplication"] = 2.0

    h4("results_fixture_park_h4c_dup_round_out_of_geometry.json",
       "H-4c': a colony round reports duplication 3 (4 worker files, 1 unique) against the "
       "per-round geometry bound of 2 -> out of geometry -> PARK. The scalar stays the mean of its "
       "own per-round readings, so the clause fails rather than the schema.", m_h4c, ("H-4c'",))

    # H-4d's failing route is built as a SPEC override, not a mutation: the rho block, both handed
    # blocks and all four hashes follow the cold record's own failure mode.
    spd = cell(n_broken=11)
    spd[14]["cold"] = "noshape"
    res = build({XC: spd, YC: cell(n_broken=8)})
    out.append((write("results_fixture_park_h4d_recording_site.json", res,
                      "H-4d: one cold run is a token-verified FAIL that recorded NO failure mode "
                      "(the recording-site clause), which also makes that draw non-comparable. The "
                      "contrast still ADOPTs (X=11/14 vs Y=8/15, Y >= 11-3=8) and every other "
                      "clause passes -> PARK, H-4d alone.", "PARK"), "PARK", ("H-4d",)))

    def m_h4e_set(r):
        d = D(r, XC, 6)["hot"][CONTROL]
        d["replayed_vector"][PROPS[0]] = False      # the recorded set for it is [True]

    h4("results_fixture_park_h4e_reading_outside_set.json",
       "H-4e' shape 1: a fresh replay reads a property OUTSIDE its own recorded reading set (the "
       "modal reading is True and the set is [True]) -> PARK. The clause is a membership test, not "
       "an equality test on the vector.", m_h4e_set, ("H-4e'",))

    def m_h4e_exit(r):
        D(r, XC, 7)["hot"][TREATMENT]["replayed_exit"] = 0

    h4("results_fixture_park_h4e_replay_exit_drift.json",
       "H-4e' shape 2: the replay's EXIT disagrees with the recorded exit (0 vs 1) -> PARK. Law 2's "
       "relaxation is a relaxation of the reading, not of the exit.", m_h4e_exit, ("H-4e'",))

    def m_h4f_worker(r):
        D(r, XC, 9)["hot"][CONTROL]["output_ceiling_tokens"] = 8000

    h4("results_fixture_park_h4f_worker_ceiling_drift.json",
       "H-4f shape 1: one worker record reports an 8000-token per-call ceiling while the harness "
       "records 4000 -> the workers' ceiling is not constant across the run -> PARK.", m_h4f_worker,
       ("H-4f",))

    def m_h4f_recorder(r):
        D(r, XC, 9)["recorder"]["output_ceiling_tokens"] = WORKER_CEILING

    h4("results_fixture_park_h4f_recorder_ceiling_drift.json",
       "H-4f shape 2: one recorder block reports the WORKERS' 4000-token ceiling instead of its own "
       "6000 -> the two ceilings are separate recorded parameters and neither may drift -> PARK.",
       m_h4f_recorder, ("H-4f",))

    def m_h4g_extra(r):
        d = D(r, XC, 4)
        d["rho"]["rung4_block"] = d["rho"]["rung4_block"] + "\nHINT: try wrapping the accept."
        d["hot"][TREATMENT]["handed_record_hash"] = sha256_text(d["rho"]["rung4_block"])

    h4("results_fixture_park_h4g_r4_extra_line.json",
       "H-4g shape 1: the assembled rung-4 block carries an extra NON-coupling line. The two "
       "handed blocks must differ ONLY in the section 3 COUPLING/COUPLED_PROPERTY lines, or the "
       "rung comparison is not a comparison -> PARK.", m_h4g_extra, ("H-4g",))

    def m_h4g_payload(r):
        d = D(r, XC, 10)
        d["rho"]["rung4_block"] = r4_block(d["rho"]["rung3_block"],
                                           "something the recorder never said",
                                           f"{SPEC}::{MIRROR}")
        d["hot"][TREATMENT]["handed_record_hash"] = sha256_text(d["rho"]["rung4_block"])

    h4("results_fixture_park_h4g_coupling_content_drift.json",
       "H-4g shape 2: the handed COUPLING payload is additive and coupling-only, but it is not the "
       "recorder's own hypothesis -> the block is not faithful to the instrument that produced it "
       "-> PARK.", m_h4g_payload, ("H-4g",))

    def m_h4h_not_invoked(r):
        D(r, XC, 6)["recorder"]["invoked"] = False

    h4("results_fixture_park_h4h_recorder_not_invoked.json",
       "H-4h shape 1: the recorder block says the recorder was never invoked, while the draw "
       "carries a parsed emission -> the registered protocol was not followed -> PARK.",
       m_h4h_not_invoked, ("H-4h",))

    def m_h4h_wide(r):
        d = D(r, XC, 7)["recorder"]
        d["source_visibility"]["seen"] = list(d["source_visibility"]["seen"]) + ["check/"]

    h4("results_fixture_park_h4h_visibility_wide.json",
       "H-4h shape 2: the recorder's visibility window is wider than the protocol (it saw "
       "`check/`, which is withheld) -> the coupling it emitted was produced with the answer in "
       "view -> PARK.", m_h4h_wide, ("H-4h",))

    def m_h4h_retry(r):
        d = D(r, XC, 8)["recorder"]
        d["attempts"] = d["attempts"] + [{"parsed": True, "failure_class": None,
                                          "completion_tokens": 210, "latency_s": 3.0,
                                          "cost_usd": 0.001}]
        d["tool_calls"] = 2
        d["completion_tokens"] = [a["completion_tokens"] for a in d["attempts"]]
        d["cost_usd"] = round(sum(a["cost_usd"] for a in d["attempts"]), 9)
        d["latency_s"] = round(sum(a["latency_s"] for a in d["attempts"]), 9)

    h4("results_fixture_park_h4h_retry_after_parse.json",
       "H-4h shape 3: a second attempt was spent although the FIRST parsed. The retry is a "
       "declared one-shot on parse failure (I-2), not a rescue -> PARK.", m_h4h_retry, ("H-4h",))

    xj = arm_override(cell(n_broken=11), CONTROL, ["broken"] * 5 + ["clean"] * 10)
    yj = arm_override(cell(n_broken=8), CONTROL, ["broken"] * 15)
    out.append((write("results_fixture_park_h4j_direction_inverted.json", build({XC: xj, YC: yj}),
                      "H-4j: the gating arm (C1_field) says X > Y (11 vs 8) but the R3 arm says "
                      "Y exceeds X by 10, which is more than the 3/15 margin -> the direction of "
                      "the contrast does not hold across the colony arms -> PARK. An arm that "
                      "contradicts the gating arm is not averaged away.", "PARK"), "PARK",
                     ("H-4j",)))

    # ================= H-4u: the decoupled corpus must show one non-singleton union ============
    out.append((write("results_fixture_inconclusive_h4u_singleton_unions.json",
                      build({XC: cell(n_broken=11), YC: cell(n_single=15)}),
                      "H-4u: the decoupled cell fixes the core WITHOUT the mirror on every draw, "
                      "so every union is the singleton {core} — the corpus scored is not the "
                      "corpus registered -> INCONCLUSIVE (exit 4), before any content clause is "
                      "read. This is the clause that stops EXP-014's singleton-union outcome "
                      "repeating unnoticed.", "INCONCLUSIVE"), "INCONCLUSIVE", ("H-4u",)))

    # ================= C-1: the clean-conversion clause fires in BOTH directions ==============
    out.append((write("results_fixture_close_c1_clean_conversion_no_regression.json",
                      build({XC: cell(n_broken=0), YC: cell(n_broken=0)}),
                      "C-1 direction 1: every arm turns the CORE on and regresses NOTHING, so "
                      "clean_conversion == target_conversion on every draw (the clause is not "
                      "vacuous in the direction that lets a conversion count). With no mirror "
                      "regression anywhere, E3-1 is unmet -> CLOSE: the verifier asserts the "
                      "ladder labels through the gate's own _derived_clean/ladder.", "CLOSE"), "CLOSE",
                     None))

    xwm = cell(n_broken=15)
    null_draws(xwm, 13, 14, 15)
    ywm = cell(n_broken=15)
    null_draws(ywm, 13, 14, 15)
    out.append((write("results_fixture_graduate_c1_whack_a_mole_every_draw.json",
                      build({XC: xwm, YC: ywm}),
                      "C-1 direction 2: every arm turns the CORE on AND spends the mirror, so "
                      "clean_conversion == 0 with target_conversion > 0 on every draw "
                      "(whack_a_mole on all 120 arm-draws) -> the clause FIRES. E1 clears at "
                      "exactly 12/15 in both cells (ITT fallbacks on draws 13-15), X=15 Y=15 "
                      "ADOPTs, and every blocking clause passes -> GRADUATE. A promotion whose "
                      "every conversion is a substitution is exactly what this experiment is "
                      "about.", "GRADUATE"), "GRADUATE", None))

    # ================= C-2: the dose rule, one text, BOTH directions ==========================
    out.append((write("results_fixture_graduate_c2_dose_names_violated_property.json",
                      build({XC: cell(n_broken=11, rec_kind="violated"),
                             YC: cell(n_broken=8, rec_kind="violated")}),
                      "C-2 (EXP-014 results.md section 5 Finding 2): the recorder names THE "
                      "VIOLATED PROPERTY on every draw. Under section 3.2 that is a legitimate "
                      "`uncoupled` dose, and H-4h must PASS — EXP-014's H-4h fired on exactly "
                      "this record and contradicted its own brief. X=11 Y=8 ADOPTs -> GRADUATE.",
                      "GRADUATE"), "GRADUATE", None))

    def m_c2_contradiction(r):
        d = D(r, XC, 6)
        d["recorder"]["coupled_property"] = f"{SPEC}::{CORE}"
        d["recorder"]["dose"] = "coupled"      # section 3.2's own text derives `uncoupled`

    res = build({XC: cell(n_broken=11, rec_kind="violated"),
                 YC: cell(n_broken=8, rec_kind="violated")})
    m_c2_contradiction(res)
    out.append((write("results_fixture_park_h4h_dose_contradicts_text.json", res,
                      "C-2 direction 2: one record's `dose` FIELD says `coupled` while its own "
                      "coupled_property is the violated property, which section 3.2's text "
                      "derives as `uncoupled` -> H-4h fails, alone -> PARK. The one dose text is "
                      "the gate's, and a record cannot carry two.", "PARK"), "PARK", ("H-4h",)))

    # ================= schema errors: exit 3, never a verdict =================================
    def err(name, why, mut=None, specs=None, strip_hot=False):
        r = build(specs or base(), strip_hot=strip_hot)
        if mut is not None:
            mut(r)
        out.append((write(name, r, why), None, None))

    err("results_fixture_error_declared_admitted_disagrees.json",
        "the declared admitted_instances drop a cell the probe records admit — a declared set may "
        "not disagree with its own probes",
        lambda r: r["meta"]["admitted_instances"].__setitem__(XC, []))

    err("results_fixture_error_mode_on_pass.json",
        "a failure_mode on a PASS run — only a token-verified FAIL may carry a failure mode",
        lambda r: D(r, XC, 12)["hot"][CONTROL].__setitem__("failure_mode", "PROPERTY"))

    err("results_fixture_error_conversion_disagrees.json",
        "conversion disagrees with the recorded vector (the CORE passes, conversion says 0)",
        lambda r: D(r, XC, 13)["hot"][TREATMENT].__setitem__("conversion", 0))

    err("results_fixture_error_missing_instance.json",
        "a sealed instance is missing from a cell's draw block while meta.cells still declares it",
        lambda r: r["cells"][YC].pop("y-15"))

    err("results_fixture_error_r4_handed_hash_drift.json",
        "the R4 handed hash does not match the assembled rung-4 block",
        lambda r: D(r, XC, 11)["hot"][TREATMENT].__setitem__(
            "handed_record_hash", "sha256:" + "f" * 64))

    err("results_fixture_error_geometry_drift.json",
        "the harness geometry drifted (5 workers) — section 4.1 holds it at 3",
        lambda r: r["meta"]["harness"].__setitem__("workers", 5))

    err("results_fixture_error_worker_ceiling_drift.json",
        "the WORKERS' registered ceiling drifted in the harness block (HELD at 4000 by I-1)",
        lambda r: r["meta"]["harness"].__setitem__("worker_output_ceiling_tokens", 8000))

    err("results_fixture_error_recorder_ceiling_drift.json",
        "the RECORDER's own ceiling drifted in the harness block (6000, and separate from the "
        "workers')",
        lambda r: r["meta"]["harness"].__setitem__("recorder_output_ceiling_tokens", 4000))

    def m_sentinel(r):
        d = D(r, XC, 12)
        d["rho"]["rung4_block"] = d["rho"]["rung4_block"] + f"\nASSERTION: {GATE.SENTINEL} here"
        d["hot"][TREATMENT]["handed_record_hash"] = sha256_text(d["rho"]["rung4_block"])

    err("results_fixture_error_sentinel_leak.json",
        "the redaction sentinel 'Injected failure' leaked into an assembled handed block", m_sentinel)

    err("results_fixture_error_completion_tokens_null.json",
        "no per-call completion token reading — a null list is not a measurement",
        lambda r: D(r, XC, 13)["cold"][COLD].__setitem__("completion_tokens", None))

    err("results_fixture_error_unemitted_count_mismatch.json",
        "an UNEMITTED count with no itemised evidence (claims are priced, never inferred)",
        lambda r: D(r, XC, 14)["hot"][CONTROL].__setitem__("unemitted_claims", 2))

    err("results_fixture_error_dup_round_length.json",
        "duplication_per_round does not match the round count (one reading per round)",
        lambda r: D(r, XC, 9)["hot"][TREATMENT].__setitem__(
            "duplication_per_round", [0, 1, 1]))

    err("results_fixture_error_dup_scalar_not_mean.json",
        "the duplication scalar is not the mean of its own per-round readings",
        lambda r: D(r, XC, 9)["hot"][CONTROL].__setitem__("duplication", 0.0))

    err("results_fixture_error_modal_not_in_reading_set.json",
        "the modal reading is not in its own recorded reading set",
        lambda r: D(r, XC, 9)["hot"][TREATMENT]["recorded_reading_sets"].__setitem__(
            PROPS[0], [False]))

    err("results_fixture_error_reading_set_samples.json",
        "the registered offline sampling k drifted from 3",
        lambda r: D(r, XC, 9)["hot"][TREATMENT].__setitem__("reading_set_samples", 1))

    def m_null_dose_differs(r):
        d = D(r, XC, 13)
        d["recorder"] = recorder_block(prop_mode=True, fails=[CORE, PV], kind="null")
        d["rho"]["rung4_block"] = r4_block(d["rho"]["rung3_block"], "a hypothesis with no emission",
                                          f"{SPEC}::{MIRROR}")
        d["hot"][TREATMENT]["handed_record_hash"] = sha256_text(d["rho"]["rung4_block"])

    err("results_fixture_error_null_dose_blocks_differ.json",
        "a null_dose draw was handed a block other than the rung-3 block — the intention-to-treat "
        "fallback is load-bearing", m_null_dose_differs)

    def m_three_attempts(r):
        rb = D(r, XC, 10)["recorder"]
        rb["attempts"] = rb["attempts"] * 3
        rb["tool_calls"] = 3
        rb["completion_tokens"] = [a["completion_tokens"] for a in rb["attempts"]]

    err("results_fixture_error_recorder_attempts_over_retry.json",
        "more recorder attempts than the declared one retry (I-2)", m_three_attempts)

    err("results_fixture_error_probe_disagrees.json",
        "the A-0 probe block disagrees with the draw's own cold record — the probe IS that run",
        lambda r: r["meta"]["a0_probes"][2].__setitem__("checker_state", "PASS"))

    err("results_fixture_error_meta_cells_extra_instance.json",
        "meta.cells declares an instance the cells block does not carry (an invented instance)",
        lambda r: r["meta"]["cells"][XC].__setitem__("instances",
                                                    list(INST[XC]) + ["x-99"]))

    err("results_fixture_error_rho_names_property_cold_passed.json",
        "the rho block names a property its cold source PASSED — the rung-3 content is extracted, "
        "never authored",
        lambda r: D(r, XC, 7)["rho"].__setitem__("properties", [f"{SPEC}::{MIRROR}"]))

    # ====== the two POSITIVE directions the kernel's catalogue requires (METHOD-004 section 2) ====
    # Added 2026-09-16, pre-results, before any live call and at $0.00: `UNEMITTED` and
    # `STOCHASTIC_PROPERTY` need BOTH directions. The corpus already pinned the negative one for
    # each (a count with no evidence is a schema error; a replay reading OUTSIDE its set fails).
    # Without these two, "proven" would have meant "the failure direction is proven and the
    # success direction is argued", which is exactly the vacuity METHOD-004 exists to catch.
    def positive(name, why, mut):
        res = build(base())
        mut(res)
        out.append((write(name, res, why, "GRADUATE"), "GRADUATE", ()))

    def m_unemitted_itemised(r):
        d = D(r, XC, 6)["hot"][CONTROL]
        d["unemitted_claims"] = 1
        d["unemitted_events"] = [{"tokens": 4000, "latency_s": 41.0, "cost_usd": 0.0021}]

    positive("results_fixture_graduate_unemitted_itemised_claim.json",
             "UNEMITTED, the POSITIVE direction: a worker that burned its per-call ceiling and "
             "emitted nothing is a first-class counted claim carrying its own tokens/latency/cost, "
             "and the corpus still reaches its verdict (X=11 Y=8 ADOPTs -> GRADUATE). The error "
             "fixture pins the other direction: a declared count with no itemised evidence is a "
             "schema error, exit 3 — a silent zero is not an option and neither is an asserted one.",
             m_unemitted_itemised)

    def m_h4e_member(r):
        d = D(r, XC, 6)["hot"][CONTROL]
        p = PROPS[0]
        d["recorded_reading_sets"][p] = [True, False]     # k=3: two True, one False
        d["reading_disagreement_rate"][p] = 0.333
        d["replayed_vector"][p] = False                   # the replay read the MINORITY member

    positive("results_fixture_graduate_h4e_readingset_member.json",
             "H-4e' (STOCHASTIC_PROPERTY), the POSITIVE direction: the offline k=3 sampling "
             "recorded the distinct readings [True, False] with the modal True (disagreement "
             "0.333), and a fresh replay reading the MINORITY member PASSES — the clause is a "
             "membership test, so an endpoint that is invariant is no longer refused for a "
             "coin-flip property (EXP-013's H-4e cost it the whole run). The park fixture pins the "
             "other direction: a reading OUTSIDE the set still fails.",
             m_h4e_member)

    # the E1 contract itself: E1 clears, so the record is an ADMISSION CHECK, not a verdict.
    err("results_fixture_admission_e1_clears_colony_unrun.json",
        "E1 CLEARS in both cells but the colony read has not run: the gate must refuse a verdict "
        "(exit 3) rather than judge a record whose Phase B has not happened",
        specs={XC: cell(n_broken=15), YC: cell(n_broken=15)}, strip_hot=True)

    # ================================ the report ==============================================
    print(f"wrote {len(out)} fixtures to {FIXTURES}")
    verdict_counts, errors, clause_pinned = {}, 0, 0
    for name, expected, only in out:
        if expected is None:
            errors += 1
        else:
            verdict_counts[expected] = verdict_counts.get(expected, 0) + 1
        if only:
            clause_pinned += 1
    for key in sorted(verdict_counts):
        print(f"  verdict {key}: {verdict_counts[key]}")
    print(f"  (of which clause-pinned, one failing clause named: {clause_pinned})")
    print(f"  schema errors (exit 3, never a verdict): {errors}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
