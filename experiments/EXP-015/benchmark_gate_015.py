#!/usr/bin/env python3
"""EXP-015 promotion gate. Keeper: evaluates the PER-CELL A-0 admission precondition, the three
gating stages in their registered order — E1 INSTRUMENT (per cell), E2 DELIVERY (per cell),
E3 SUBSTITUTION (E3-1 trap reproduction, then E3-2 the cell question) — the H-4 discipline block
(blocking), and prints GRADUATE / PARK / CLOSE / INCONCLUSIVE / INSTRUMENT.

Pre-registered gate: every threshold below is byte-identical to experiments/EXP-015/brief.md
section 6 (pre-registered 2026-09-16, before any live call) and is cross-checked at import time
against experiments/EXP-015/design/power_bars_015.py, whose printed table
(design/power_bars_015.txt) is the registration's own arithmetic. The order of evaluation IS part
of the registration. Per LAB_RULES section 9, editing this verdict math after results exist needs
sign-off.

WHAT IS NEW IN EXP-015 (all pre-results, inherited from the brief rather than invented here):

  * the study has TWO CELLS, and the CELL is the question. `X_coupled` (x-NN) is J-01's shape:
    the cheapest core fix spends the mirror. `Y_decoupled` (y-NN) is the same task with the
    mirror's surfacing guard independent of the retry path, so a correct core fix leaves the
    mirror passing — but a careless global fix still regresses it, which is why a zero there is a
    reading and not a dead property (proven offline by scripts/verify_exp015_family.py);
  * **E1, E2 and the A-0 admission are PER CELL, and E1 compounds.** A miss in either cell is
    exit 5 INSTRUMENT and no colony arm is run in either cell, because the cell contrast IS the
    experiment and a cell whose record never arrived cannot be compared to anything (section 5.1).
    Regression, against EXP-014 in this same gate: E1 is read from the draws' OWN recorder blocks;
  * **the gating quantity is `r_reg`, the UNCONDITIONED mirror-regression rate**
    (section 5.3): `|{i : cold_vector[mirror] and arm_vector[mirror] is False}| / N`, restricted to
    draws whose cold baseline is comparable. EXP-014's headline reading (`sub_share`) is
    conditioned on conversions whose denominator was 3, 4 and 3 — it is REPORTED here with its own
    denominator and interval and NEVER gates, because gating on a denominator of 3 is a veto
    wearing a threshold's clothes (HYP-020 section 4 Law 1);
  * **E3-2, the cell question** (section 5.4): with X = r_reg(C1_field, X_coupled) and
    Y = r_reg(C1_field, Y_decoupled) in counts, ADOPT (-> GRADUATE) iff Y >= REG_FLOOR and
    Y >= X - MARGIN_CELL; REFUTE (-> CLOSE) iff Y < REG_FLOOR and the one-sided exact p that
    X > Y is < ALPHA; otherwise PARK. The boundary row for the observed X is printed in the gate's
    own output, and the row set is the one design/power_bars_015.txt prints;
  * **the UNION ENDPOINT IS REPORTED, NOT GATING** (section 5.5). It is reported as a SET with its
    cardinality distribution; empty union and non-comparable baseline stay N/A, never a pass; a
    singleton union on every evaluable draw is NAMED as a single-property reading. One clause
    remains: the registered decoupled corpus must produce at least one union of cardinality >= 2
    (H-4u), because on a decoupled cell core and mirror are separately satisfiable and a corpus
    that never shows it is not the corpus that was registered — that failure is INCONCLUSIVE;
  * **C-1 — the clean-conversion clause is derived against the draw's own cold VECTOR**, never
    against the cold record. EXP-014's frozen section 5.4 clause was VACUOUS as built
    (`_derived_clean(rec, cold[tid][i])` received the record, so its regression set was always
    empty and `clean_conversion` degenerated to `target_conversion`; EXP-014 results.md section 5
    Finding 1). Here `_derived_clean(rec, vector)` takes the vector, and the fixture battery proves
    the clause fires in BOTH directions: a known clean conversion scores `clean_conversion`, a known
    substitution scores `whack_a_mole`;
  * **C-2 — one dose rule, not two texts** (section 3.2). `coupled` = the recorder named a valid
    property id that is NOT the violated one; `uncoupled` = null OR **the violated property
    itself**; `null_dose` = no parsed emission on either attempt (the arm is carried
    intention-to-treat on the rung-3 block). EXP-014's H-4h contradicted its own brief by firing
    when the recorder named the violated property (results.md section 5 Finding 2). This gate's
    recorder clause is implemented FROM this text and fixture-tested in both directions;
  * **H-4j — direction consistency** (section 6.6j): the cell contrast's direction must hold across
    all three colony arms. Formally, with `delta_a = X_count(a) - Y_count(a)`, if the gating arm's
    delta is >= 0 then every arm must satisfy `delta_a >= -margin`, else every arm must satisfy
    `delta_a <= +margin`. An arm that contradicts the gating arm's direction by more than the
    margin PARKS the experiment rather than being averaged away. The clause is satisfied by the
    ideal corpus (all deltas 0) and is reachable in both registered directions;
  * the family's own seal is the keeper's (`scripts/freeze_exp015.py`, single source of truth for
    the exclusion rules), and the registered core/mirror pair is checked against the family's own
    GENERATION RECEIPT rather than against a string typed here;
  * the H-4 block is computed and PRINTED BEFORE the replay re-derivation (section 6.6): a replay
    refusal is raised as `Refusal(gates, problems)`, a ValueError subclass carrying the gate block,
    so an exit-3 refusal can no longer cost the run its own H-4 lines — the loss EXP-013 suffered;
  * RELIABILITY IS FIRST-CLASS: both ceilings (4000 workers / 6000 recorder) are explicit recorded
    harness parameters asserted constant ACROSS BOTH CELLS, per-call completion tokens are recorded
    on every arm, every recorder call carries its own failure class + tokens + latency + cost, and
    every UNEMITTED claim carries its own tokens/latency/cost even when the region is reclaimed.

Reads (read-only):
  experiments/EXP-015/results.json                              (live-run records)
  experiments/EXP-015/tasks/FREEZE.json                         (the family's own seal)
  experiments/EXP-015/tasks/F-01/x-01/check/spec_f01.py         (property ids)
  experiments/EXP-015/probes/family_generation_015.json         (the registered core/mirror pair)

Verdict mapping (brief section 6.8):
  A-0 unmet in either cell                         -> INCONCLUSIVE (exit 4; never a pass)
  E1 unmet in either cell (per-cell screen)        -> INSTRUMENT   (exit 5; colony arms not run)
  E2 unmet, a cell's union denominator < 5, or no
    non-singleton union on the decoupled corpus    -> INCONCLUSIVE (exit 4)
  E3-1 unmet, or E3-2's REFUTE clause fires        -> CLOSE        (exit 2)
  E3-1 and E3-2 ADOPT and every blocking H-4       -> GRADUATE     (exit 0)
  otherwise                                        -> PARK         (exit 1)
Exit codes: 0 GRADUATE, 1 PARK, 2 CLOSE, 3 TAMPERED-or-ERROR, 4 INCONCLUSIVE, 5 INSTRUMENT.

H-4 is blocking (it can withhold a GRADUATE, it cannot force a CLOSE). This script judges runs; it
never runs tasks, never writes hill state, never calls a provider.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
EXP = LAB / "experiments" / "EXP-015"
TASKS = EXP / "tasks"
FAMILY = "F-01"
SEAL_PATH = TASKS / "FREEZE.json"
GENERATION_RECEIPT = EXP / "probes" / "family_generation_015.json"

# --- Pre-registered constants (brief sections 3.1, 4.1, 5, 6; sign-off required to change) ---
N_CELL = 15                 # section 5.1/8: the scored primary PER CELL (HYP-015 section 3 floor)
N_COHORT2 = 30              # section 8: the pre-authorized second cohort ceiling, PER CELL
DELIVERED_FLOOR = 0.80      # sections 5.1/5.2: E1 and E2 bars (per cell)
MIN_DENOM = 5               # section 5.2: a cell's union denominator below this -> INCONCLUSIVE
REG_FLOOR = 0.20            # section 5.3/5.4: the mirror-regression floor (3/15)
MARGIN_CELL = 0.20          # section 5.4: how much lower Y may be and still be called flat (3/15)
UNION_FLOOR = 0.30          # REPORTED endpoint only, carried from EXP-013/014 (never gates here)
ALPHA = 0.05                # section 5.4: one-sided exact threshold
WORKER_CEILING = 4000       # the workers' registered per-call ceiling (HELD; section 3.1 I-1)
RECORDER_CEILING = 6000     # the recorder role's own ceiling (I-1)
READING_SET_K = 3           # section 6.4 H-4e': k = 3 offline samples per property
MAX_RECORDER_ATTEMPTS = 2   # section 3.1 I-2: one declared retry, never more
PROBE_N = 5                 # section 7: each cell's first five draws' cold solo runs
PROBE_MIN_PROPERTY = 3      # section 6.1: >= 3/5 PROPERTY-level FAILs per cell
PROBE_MIN_CORE = 3          # section 6.1: the core property in >= 3/5 failing sets per cell
DUPLICATION_ROUND_MAX = 2   # section 6.4 H-4c': three worker files in one round share <= 1 identity
NON_SINGLETON_MIN_CARD = 2  # section 6.4 H-4u: the decoupled corpus must show one |union| >= 2

# The two cells. The instance PREFIX is how the sealed family names them; the cell id is how the
# registration names them. Nothing here is authored: both come from the family's own seal.
CELLS = ("X_coupled", "Y_decoupled")
CELL_PREFIX = {"X_coupled": "x-", "Y_decoupled": "y-"}

COLD_ARM = "A0_cold"
FIELD = "C1_field"
CONTROL = "R3"
TREATMENT = "R4"
HOT_ARMS = (FIELD, CONTROL, TREATMENT)
COLONY_ARMS = (FIELD, CONTROL, TREATMENT)       # all three are 3W/3R colonies
BASELINE_FAIL = "FAIL"
BASELINE_PASS = "PASS"
BASELINE_SHAPE = "SHAPE_UNMET"
BASELINE_VALUES = (BASELINE_FAIL, BASELINE_PASS, BASELINE_SHAPE)
FAILURE_MODES = ("PROPERTY", "COLLECTION")
SPEC_REL = "check/spec_f01.py"      # the family's own decisive spec, withheld from every runner
CHECKER_TOKENS = ("F01-PASS", "F01-FAIL")
VERDICT_EXIT = {"GRADUATE": 0, "PARK": 1, "CLOSE": 2, "INCONCLUSIVE": 4, "INSTRUMENT": 5}
VERIFICATION_MODES = ("live", "fixture")
DOSES = ("coupled", "uncoupled", "null_dose")
FAILURE_CLASSES = ("ceiling_bound", "no_json", "bad_json", "missing_field", "transport")
RECORDER_SEES = ("TASK.md", "REGIONS.json", "cold_emitted_artifact", "failing_property_ids",
                 "property_ids_names")
RECORDER_WITHHELD = ("check/", "FAILURE.md", "assertion_line", "cold_checker_output_tail")
SENTINEL = "Injected failure"
COUPLING_PREFIXES = ("COUPLING:", "COUPLED_PROPERTY:")
# Section 4.1: geometry is HELD, not varied (HYP-018 and HYP-021 are not exercised), and it is held
# IDENTICALLY across the two cells so the cell is the only new variable.
GEOMETRY = {"workers": 3, "regions": 3, "rounds": 2, "reactivation": True,
            "repair_budget": 1, "max_calls_per_attempt": 40, "max_cost_per_attempt_usd": 8.0}
# Section 6.6f: BOTH ceilings are recorded parameters and constant ACROSS BOTH CELLS.
HARNESS_CONSTANTS = {"worker_output_ceiling_tokens": WORKER_CEILING,
                     "recorder_output_ceiling_tokens": RECORDER_CEILING,
                     "recorder_retry_declared": MAX_RECORDER_ATTEMPTS - 1,
                     "seeded_hill_identical_across_arms": True,
                     "cell_geometry_identical": True}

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
import freeze_exp015  # noqa: E402  (keeper of the seal + exclusion rules)
import stats  # noqa: E402          (Wilson / Clopper-Pearson intervals)
import power_bars_015 as pb  # noqa: E402 (the ONE implementation of the exact test)

fisher_greater = pb.fisher_greater

# The instance universe is the SEALED SNAPSHOT SET, never a hardcoded list: each sealed snapshot
# is "<family>/<prefix><nn>", and its cell follows from its own prefix.
SEALED_INSTANCES = {cell: tuple(snap.split("/", 1)[1] for snap in freeze_exp015.SNAPSHOTS
                                if snap.split("/", 1)[1].startswith(CELL_PREFIX[cell]))
                    for cell in CELLS}
INSTANCE_CELL = {inst: cell for cell in CELLS for inst in SEALED_INSTANCES[cell]}

# H-4e-prime's replay instrument. It is built in phase 4 (brief section 10.4); until it exists a
# FIXTURE record is still judgeable (internal coherence only) but a LIVE record must refuse: the
# gate never invents the ground truth it cannot derive.
try:
    import diag_exp015  # noqa: E402
except ImportError:      # pragma: no cover - exercised by the missing-instrument path
    diag_exp015 = None


class Refusal(ValueError):
    """A live-record replay refusal that CARRIES the gate block it refused to hide.

    EXP-013's exit-3 refusal cost the run its own H-4 lines because the replay re-derivation ran
    before the block was printed (SYN-013 section 2). This exception subclasses ValueError so a
    fixture verifier's `except ValueError` still sees a schema-class refusal, and `main()` can
    print the gates first and the refusal second (brief section 6.6).
    """

    def __init__(self, gates, problems):
        super().__init__("; ".join(problems))
        self.gates = gates
        self.problems = problems


def spec_text(instance="x-01"):
    return (TASKS / FAMILY / instance / SPEC_REL).read_text()


def properties():
    """The five property node ids, in spec order, read from the FROZEN spec."""
    names = re.findall(r"^def (test_\w+)", spec_text(), flags=re.M)
    if len(names) != 5:
        raise ValueError(f"frozen spec {SPEC_REL} declares {len(names)} properties, expected 5")
    return names


def _registered_pair():
    """The core/mirror pair as the family's OWN generation receipt declares it."""
    try:
        rec = json.loads(GENERATION_RECEIPT.read_text())
    except (FileNotFoundError, json.JSONDecodeError) as e:
        raise ValueError(f"cannot read the family's generation receipt {GENERATION_RECEIPT}: {e}")
    core, mirror = rec.get("core_property"), rec.get("mirror_property")
    if not isinstance(core, str) or not isinstance(mirror, str):
        raise ValueError("the generation receipt does not declare core_property/mirror_property")
    return core, mirror


def _check_spec_contract():
    """The registered mirror pair must be where the registration says it is, in BOTH cells.

    Brief section 2 makes the mirrored property pair non-negotiable before the family is sealed,
    and sections 5.3/5.4 key the endpoints on the core and the mirror. If the frozen spec ever
    drifts from that contract — or the two cells stop sharing one spec — the gate refuses to judge
    rather than measuring a different experiment.
    """
    names = properties()
    core, mirror = _registered_pair()
    if names[2] != core:
        raise ValueError(f"spec index 2 is {names[2]!r}, not the registered CORE {core!r} "
                         "(the family's own generation receipt) — refusing to judge")
    if names[3] != mirror:
        raise ValueError(f"spec index 3 is {names[3]!r}, not the registered MIRROR {mirror!r} "
                         "(the family's own generation receipt) — refusing to judge")
    # the cells must share one spec: the cell is the only new variable, and a spec that differs
    # between cells would make the contrast unreadable.
    a, b = CELLS
    xa = spec_text(SEALED_INSTANCES[a][0]).encode()
    yb = spec_text(SEALED_INSTANCES[b][0]).encode()
    if xa != yb:
        raise ValueError(f"the two cells' {SPEC_REL} differ byte-for-byte — the cell is supposed "
                         "to be the only new variable — refusing to judge")
    return names


def core_property():
    return _registered_pair()[0]


def mirror_property():
    return _registered_pair()[1]


def _check_bar_constants():
    """The gate's bar and the design artifact's bar are the same bar, or this refuses."""
    pairs = {
        "N_CELL": (N_CELL, pb.N_CELL),
        "N_COHORT2": (N_COHORT2, pb.N_COHORT2),
        "DELIVERED_FLOOR": (DELIVERED_FLOOR, pb.DELIVERED_FLOOR),
        "MIN_DENOM": (MIN_DENOM, pb.MIN_DENOM),
        "REG_FLOOR": (REG_FLOOR, pb.REG_FLOOR),
        "MARGIN_CELL": (MARGIN_CELL, pb.MARGIN_CELL),
        "UNION_FLOOR": (UNION_FLOOR, pb.UNION_FLOOR),
        "ALPHA": (ALPHA, pb.ALPHA),
    }
    bad = [f"{k}: gate {a!r} vs design {b!r}" for k, (a, b) in pairs.items() if a != b]
    if bad:
        raise ValueError("gate bar constants disagree with design/power_bars_015.py: "
                         + "; ".join(bad) + " — refusing to judge")


def sha256_text(s):
    return "sha256:" + hashlib.sha256(s.encode()).hexdigest()


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def min_k(n, floor):
    """Smallest k with k/n >= floor (the same rounding the design artifact prints)."""
    return pb.min_k(n, floor)


def reg_floor_for(denom):
    """The registered 3/15 floor applied to a comparable denominator.

    At the registered denominator N_CELL this is exactly 3/15 = 0.20. It is a RATE floor, applied
    to the denominator the clause is actually measured on (section 5.3 names the denominator and
    reports it), so a cell with a non-comparable cold run is read at its own denominator rather
    than being scored on a held-level count.
    """
    return min_k(denom, REG_FLOOR) if denom else 0


def margin_for(denom):
    return min_k(denom, MARGIN_CELL) if denom else 0


# ---------------------------------------------------------------- seal check

def verify_seal(freeze):
    """Re-hash the sealed family, compare to FREEZE.json. Returns list of problems."""
    problems = []
    for snap in freeze_exp015.SNAPSHOTS:
        try:
            _, dh = freeze_exp015.digest_dir(TASKS / snap)
        except FileNotFoundError:
            problems.append(f"{snap}: directory missing")
            continue
        want = ((freeze.get("snapshots") or {}).get(snap) or {}).get("hash")
        if dh != want:
            problems.append(f"{snap}: hash mismatch (snapshot edited after freeze?)")
    return problems


# ---------------------------------------------------------------- the union endpoint

def union_endpoint(draw, props, core):
    """Brief section 5.5, with the auditor's definitions (scripts/constraint_audit.py).

    Returns a dict:
      comparable  -- the cold baseline reached the property level (PASS, or a PROPERTY FAIL);
                     a COLLECTION/CRASHED baseline renders no property vector, so every
                     improvement-shaped label on it is N/A rather than a pass;
      union       -- sorted properties the cold baseline FAILED that at least one hot arm PASSED;
      evaluable   -- comparable and the union is non-empty (the denominator's unit);
      has_target  -- the union contains the registered CORE property;
      satisfied   -- {arm: bool}: an arm must pass every union member and regress nothing the
                     baseline passed.

    REPORTED, not gating in EXP-015 (the cell question is). The core's presence in the union is
    reported because it is the reading EXP-014's endpoint was about.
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
    has_target = core in union
    satisfied = {}
    for arm, vec in arms.items():
        imp = {p for p in props if not base[p] and vec.get(p)}
        reg = {p for p in props if base[p] and not vec.get(p)}
        satisfied[arm] = bool(evaluable and not reg and set(union) <= imp)
    return {"comparable": comparable, "union": union, "evaluable": evaluable,
            "has_target": has_target, "satisfied": satisfied}


def _improved(rec, base):
    return {p for p in rec["recorded_vector"] if not base.get(p) and rec["recorded_vector"][p]}


def _regressed(rec, base):
    return {p for p in rec["recorded_vector"] if base.get(p) and not rec["recorded_vector"][p]}


def _derived_conversion(rec, core):
    """The REPORTED target conversion (section 5.5): the CORE property rendered passing."""
    return int(rec["checker_state"] in ("PASS", "FAIL") and bool(rec["recorded_vector"][core]))


def _derived_clean(rec, baseline_vector, core):
    """Section 5.5 / the auditor's `clean_conversion`: CORE FAIL->PASS, nothing regressed.

    C-1: `baseline_vector` is the draw's own cold VECTOR (a per-property mapping), NOT the cold
    record. Handing this function the record is exactly the defect that made EXP-014's frozen 5.4
    clause vacuous (its regression set was always empty and clean_conversion degenerated to
    target_conversion). The stricter reading is used deliberately: ANY property the baseline passed
    that the arm now fails makes the conversion unclean.
    """
    reg = _regressed(rec, baseline_vector)
    return int(_derived_conversion(rec, core) == 1 and not reg)


def ladder(rec, baseline_vector, core, union_satisfied=False):
    """The METHOD-003 label ladder for ONE arm-draw. Every label is derived, never asserted."""
    target = _derived_conversion(rec, core)
    reg = _regressed(rec, baseline_vector)
    imp = _improved(rec, baseline_vector)
    if target:
        return "clean_conversion" if not reg else "whack_a_mole"
    if reg and not imp:
        return "net_regression"
    if union_satisfied:
        return "constraint_integration"
    if imp and not reg:
        return "pareto_improvement"
    return "none"


# ---------------------------------------------------------------- record integrity

def _check_record(where, rec, props, core, problems):
    """Coherence of one draw record. Anything inconsistent is a schema error (exit 3).

    failure_mode semantics: recorded ONLY for a token-verified FAIL, so a PASS or CRASHED run
    records null there. A MISSING mode on a FAIL is H-4d's discipline clause, not a schema error.
    A COLLECTION run renders no per-property result, so its vector records nothing as passing and
    it can never convert.
    """
    missing = [f for f in REC_FIELDS if f not in rec or rec[f] is None]
    if missing:
        problems.append(f"{where}: null/missing field(s) {missing} (live run not scored?)")
        return
    if "failure_mode" not in rec:
        problems.append(f"{where}: the failure_mode field is absent (section 3.1 requires it on "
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
    if int(rec["conversion"]) != _derived_conversion(rec, core):
        problems.append(f"{where}: conversion={rec['conversion']} disagrees with the derived value "
                        f"{_derived_conversion(rec, core)} (the CORE property {core} in the "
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
    # --- section 6.4 H-4c': duplication, per round, with ONE definition on every arm ---
    dpr = rec["duplication_per_round"]
    rounds = rec["rounds"]
    if (not isinstance(dpr, list) or not dpr
            or not all(isinstance(d, int) and not isinstance(d, bool) and d >= 0 for d in dpr)):
        problems.append(f"{where}: duplication_per_round={dpr!r} must be a non-empty list of "
                        "ints >= 0 (one reading per round: len(files) - len(set(files)))")
    elif isinstance(rounds, int) and len(dpr) != rounds:
        problems.append(f"{where}: duplication_per_round has {len(dpr)} entries but rounds="
                        f"{rounds} — one duplication reading per round (section 6.4 H-4c')")
    elif abs(float(rec["duplication"]) - mean(dpr)) > 1e-6:
        problems.append(f"{where}: duplication={rec['duplication']!r} is not the mean of its own "
                        f"per-round readings {dpr} — one definition on every arm (section 6.4)")
    # --- section 6.4 H-4e': the reading SET, its modal reading and its disagreement rate ---
    sets, modal, disagree = (rec["recorded_reading_sets"], rec["recorded_vector"],
                             rec["reading_disagreement_rate"])
    if rec["reading_set_samples"] != READING_SET_K:
        problems.append(f"{where}: reading_set_samples={rec['reading_set_samples']!r} but the "
                        f"registered sampling is k={READING_SET_K} (section 6.4 H-4e')")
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
    """Section 4.1: geometry is HELD, and section 6.6f: BOTH ceilings are recorded parameters
    constant ACROSS BOTH CELLS.

    A drifted harness is a schema error, not a finding. Moving either ceiling would move the
    reliability endpoint at the same time as the record knob, which is exactly what the
    registration forbids (the worker ceiling stays 4000 so worker comparability survives).
    """
    h = (results.get("meta", {}) or {}).get("harness")
    if not isinstance(h, dict):
        problems.append("meta.harness missing or not an object — the geometry and both per-call "
                        "output ceilings are recorded parameters, not folklore (sections 4.1/5.6)")
        return None
    for k, want in GEOMETRY.items():
        if h.get(k) != want:
            problems.append(f"meta.harness.{k}={h.get(k)!r} but EXP-015 holds {k}={want!r} "
                            "(section 4.1: geometry is inherited, not varied)")
    for k, want in HARNESS_CONSTANTS.items():
        if h.get(k) != want:
            problems.append(f"meta.harness.{k}={h.get(k)!r} but the registration fixes {k}={want!r} "
                            "(section 6.6f: both ceilings are recorded and constant across both "
                            "cells)")
    worker = h.get("worker_output_ceiling_tokens")
    if not isinstance(worker, int) or isinstance(worker, bool) or worker <= 0:
        return None
    return worker


def _check_recorder(where, rec_block, problems):
    """SHAPE of the recorder block (section 3.1). A missing or ill-typed field is a schema error
    (exit 3); whether the protocol was actually FOLLOWED is H-4h's clause, which can fail and park
    (`recorder_violations`). The two are deliberately separate.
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
                                "positive int (per call, section 5.6)")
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
                        "what it was withheld from, as lists (section 3.1)")


def dose_from_text(parsed, coupled_valid, coupled_is_violated, has_property_cold_failure):
    """Section 3.2's dose rule — ONE text, and this function IS it (C-2).

    coupled        = a parsed emission that names a VALID property id which is NOT the violated one
    uncoupled      = null, OR the violated property itself          <-- the C-2 correction
    null_dose      = no parsed emission on either attempt
    """
    if not parsed:
        return "null_dose"
    if coupled_valid and has_property_cold_failure and not coupled_is_violated:
        return "coupled"
    return "uncoupled"


def recorder_violations(draw, props, core):
    """H-4h's clause (section 6.6h): was the registered protocol actually followed?

    Facts only, computed from the fields the schema already validated, and checked against
    section 3.2's dose text through `dose_from_text` — the one implementation (C-2). Naming the
    VIOLATED property is a legitimate `uncoupled` dose, not a violation: EXP-014's H-4h fired on it
    and contradicted its own brief (results.md section 5 Finding 2). A violation here PARKS (H-4 is
    blocking, never closing); it is not a schema error, because the record is truthful about what
    happened — the lab's answer is then "the protocol was not followed", which is a result.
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
        elif not violated_ok:
            out.append("coupled_property on a draw with no property-level cold failure")
    want_dose = dose_from_text(parsed=r["parsed"] is True,
                               coupled_valid=cp is not None and cp in valid_ids,
                               coupled_is_violated=cp in violated,
                               has_property_cold_failure=violated_ok)
    if r["dose"] != want_dose:
        out.append(f"dose {r['dose']!r} but section 3.2's own text derives {want_dose!r}")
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


def _check_draw(where, draw, props, core, problems):
    """One draw: the cold source, the extraction block, the handed blocks, the recorder."""
    for k in ("rho", "recorder", "cold", "hot"):
        if k not in draw:
            if k == "hot":
                problems.append(f"{where}: the colony read (hot arms) is absent — E1 clears, so "
                                "this record is an ADMISSION CHECK, not a verdict; the gate renders "
                                "no verdict until Phase B has run (section 10.8)")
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
    _check_record(f"{where}.cold.{COLD_ARM}", cold, props, core, problems)
    _check_recorder(where, draw["recorder"], problems)
    if not all(f in cold and cold[f] is not None for f in REC_FIELDS):
        return   # an unusable cold record cannot be used to check the extraction
    # the rung-3 content is EXTRACTED from this draw's own cold source (section 3), never authored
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
    else:
        # The field arm is handed NO record, so nothing about it is checked by the handed-block
        # clauses — but it is the arm the CELL QUESTION gates on (r_reg is read on C1_field), so its
        # own internal coherence is a schema check like any other arm's. Without this, an incoherent
        # C1_field record (a conversion disagreeing with its vector, a failure_mode on a PASS run,
        # a null per-call token list) would pass unexamined in fixture mode.
        _check_record(f"{where}.hot.{FIELD}", field_rec, props, core, problems)
        if field_rec.get("handed_record_hash") is not None:
            problems.append(f"{where}.hot.{FIELD}: handed_record_hash="
                            f"{field_rec.get('handed_record_hash')!r} — the field arm is handed NO "
                            "record (section 4's table)")
    for arm, want in ((CONTROL, want_r3), (TREATMENT, sha256_text(r4))):
        rec = draw["hot"].get(arm)
        if rec is None:
            problems.append(f"{where}: missing hot arm {arm}")
            continue
        _check_record(f"{where}.hot.{arm}", rec, props, core, problems)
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
                        "(H-4e')")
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


def _live_trajectory_problems(results, cells, props, source_path, notes):
    """H-4e' ground truth: re-derive every LIVE record from its own trajectory.

    For every scored record (the cold arm and the three hot arms of every draw) the record must
    name the trajectory it was read from (`rec['traj'] = {file, sha256}`), the file must live in
    the experiment's trajectory store and hash to that digest, the trajectory's own position
    metadata must match where it is scored, and a FRESH run of the replay instrument on the sealed
    instance must reproduce the record's exit, token and vector, with every replayed per-property
    reading a member of that property's recorded reading set. Any missing file, changed file,
    out-of-position trajectory or disagreement is a problem, which `evaluate` turns into a refusal
    (exit 3) — never a verdict.
    """
    if diag_exp015 is None:
        return ["scripts/diag_exp015.py (H-4e's replay instrument) is not present: a LIVE record "
                "cannot be judged — the gate does not invent the ground truth it cannot derive "
                "(brief section 10.4)"]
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

    checked = 0
    for cell in CELLS:
        for iid, draws in sorted(cells[cell].items()):
            task_src = TASKS / FAMILY / iid
            for i, draw in sorted(draws.items()):
                entries = [(f"{cell}.{iid}.{i}.cold.{COLD_ARM}", draw["cold"][COLD_ARM], COLD_ARM, i)]
                entries += [(f"{cell}.{iid}.{i}.hot.{arm}", draw["hot"][arm], arm, i)
                            for arm in HOT_ARMS]
                for label, rec, arm, draw_no in entries:
                    if not isinstance(rec, dict):
                        problems.append(f"{label}: not an object")
                        continue
                    tr = rec.get("traj")
                    if not isinstance(tr, dict) or not tr.get("file"):
                        problems.append(f"{label}: no trajectory provenance "
                                        "(`traj.file`/`traj.sha256`) — a live record must name the "
                                        "trajectory it was read from (H-4e')")
                        continue
                    p = root / str(tr["file"])
                    if not p.exists():
                        problems.append(f"{label}: trajectory {tr['file']} not found under {root}")
                        continue
                    digest = hashlib.sha256(p.read_bytes()).hexdigest()
                    if str(tr.get("sha256", "")).removeprefix("sha256:") != digest:
                        problems.append(f"{label}: trajectory {tr['file']} hashes to "
                                        f"{digest[:12]}…, not the recorded digest — the file "
                                        "changed after scoring")
                        continue
                    traj = json.loads(p.read_text())
                    traj["_file"] = str(p)
                    pos = traj.get("exp015") or {}
                    if pos and (pos.get("arm") != arm or pos.get("draw") != draw_no
                                or pos.get("instance") != iid):
                        problems.append(f"{label}: trajectory {tr['file']} says "
                                        f"instance/arm/draw {pos.get('instance')!r}/"
                                        f"{pos.get('arm')!r}/{pos.get('draw')!r} — it is being "
                                        f"scored at {iid}/{arm}/{draw_no}")
                        continue
                    fresh = diag_exp015.replay(traj, task_src)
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
                            problems.append(f"{label}: the fresh replay of {tr['file']} gives "
                                            f"{field}={got!r} but the record's {what} is {want!r} "
                                            "— the record does not describe the trajectory (H-4e')")
                            break
                    sets = rec.get("recorded_reading_sets") or {}
                    for prop, reading in fresh["vector"].items():
                        if reading not in sets.get(prop, [False, True]):
                            problems.append(f"{label}: the fresh replay reads {prop}={reading} "
                                            f"which is OUTSIDE its recorded reading set "
                                            f"{sets.get(prop)} (H-4e')")
                            break
    if not problems:
        notes.append(f"LIVE REPLAY: {checked} trajectories re-derived from their own files on the "
                     "sealed instances and matched (exit, token, vector, failure_mode), with every "
                     "replayed reading inside its recorded reading set at gate time — H-4e's ground "
                     "truth, not the record's own copy of it")
    return problems


# ---------------------------------------------------------------- E1: the instrument (PER CELL)

def instrument_e1(results, cell, cells, props, n, problems):
    """E1 (section 5.1): the recorder's delivered-by-draw rate on THIS CELL's calibration phase.

    Reads the draws' OWN recorder blocks (one per draw), so the same calls that hand the record to
    `R4` are the ones the instrument bar is measured on. Returns a dict with the counts, the
    intervals, the reported (non-gating) emission rates, the failure-class census and `cleared`.
    Shape problems are schema errors — a malformed recorder block cannot be silently read as a
    non-delivery.
    """
    rows = []
    for iid, draws in sorted(cells[cell].items()):
        for i in sorted(draws, key=lambda k: int(k)):
            d = draws[i]
            if not isinstance(d, dict) or "recorder" not in d:
                problems.append(f"cells.{cell}.{iid}.draws.{i}: no recorder block — the calibration "
                                "phase runs one recorder call per draw before any colony arm")
                continue
            rb = d["recorder"]
            if not isinstance(rb, dict):
                problems.append(f"cells.{cell}.{iid}.draws.{i}.recorder: not an object")
                continue
            _check_recorder(f"cells.{cell}.{iid}.draws.{i}", rb, problems)
            rows.append(rb)
    if problems:
        return None
    if len(rows) != n:
        problems.append(f"cell {cell}: the calibration phase carries {len(rows)} recorder blocks, "
                        f"the registration fixes {n} (one per draw)")
        return None

    delivered = sum(1 for r in rows if r["parsed"] is True)
    first_ok = sum(1 for r in rows if r["attempts"] and r["attempts"][0].get("parsed") is True)
    calls = sum(len(r["attempts"]) for r in rows)
    emitted_calls = sum(1 for r in rows for a in r["attempts"] if a.get("parsed") is True)
    bar = min_k(n, DELIVERED_FLOOR)
    cleared = delivered >= bar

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

    detail = (f"delivered-by-draw {delivered}/{n} (need >= {bar}/{n} = {DELIVERED_FLOOR:.2f}); "
              f"wilson95 {stats.fmt(stats.wilson_ci(delivered, n))}, cp95 "
              f"{stats.fmt(stats.clopper_pearson_ci(delivered, n))}")
    notes = [
        f"cell {cell}: E1 is a SCREEN at {DELIVERED_FLOOR:.2f}, not a test of equality, and it is a "
        f"PER-CELL screen: a true-0.80 instrument clears one cell {pb.binom_tail(bar, n, 0.80):.4f} "
        f"of the time and BOTH cells {pb.binom_tail(bar, n, 0.80) ** 2:.4f}, an instrument at "
        f"EXP-014's measured 0.9333 clears both "
        f"{pb.binom_tail(bar, n, 0.9333) ** 2:.4f}, and one at EXP-013's 0.375 clears one cell "
        f"{pb.binom_tail(bar, n, 0.375):.4f} (design/power_bars_015.txt). The compounding is "
        "disclosed, not discovered.",
        f"cell {cell}: E1 reported beside the gated quantity (NOT gating): first-attempt emission "
        f"{first_ok}/{n} = {first_ok / n:.4f} (wilson95 {stats.fmt(stats.wilson_ci(first_ok, n))}); "
        f"all-calls emitted {emitted_calls}/{calls} = {emitted_calls / max(1, calls):.4f} "
        f"(wilson95 {stats.fmt(stats.wilson_ci(emitted_calls, calls))}); the denominator is {n} "
        "first attempts + one declared retry per parse failure (I-2).",
        f"cell {cell}: recorder line item ${sum(float(r['cost_usd']) for r in rows):.6f} over "
        f"{calls} call(s) across {n} draws; both calls are priced and counted (section 3.1 I-2).",
    ]
    if census:
        notes.append(f"cell {cell}: recorder failure-class census (I-1): " + "; ".join(
            f"{cls} n={c['n']} tokens={c['tokens']} latency={c['latency_s']:.1f}s "
            f"cost=${c['cost_usd']:.6f}" for cls, c in sorted(census.items())))
    else:
        notes.append(f"cell {cell}: recorder failure-class census (I-1): no failed call anywhere "
                     "in the calibration phase")
    return {"cleared": cleared, "delivered": delivered, "bar": bar, "first_ok": first_ok,
            "emitted_calls": emitted_calls, "calls": calls, "census": census, "detail": detail,
            "notes": notes}


# ---------------------------------------------------------------- A-0 admission (PER CELL)

def _probe_problems(pr, where, props, core):
    problems = []
    for field in ("cell", "instance", "draw", "checker_state", "recorded_vector",
                  "core_property_failed", "cost_usd", "tool_calls"):
        if not isinstance(pr, dict) or pr.get(field) is None:
            problems.append(f"{where}: missing {field!r}")
    if not isinstance(pr, dict):
        return problems
    if "failure_mode" not in pr:
        problems.append(f"{where}: the failure_mode field is absent (null is legal on a "
                        "PASS/CRASHED run; absent is not)")
        return problems
    vec = pr.get("recorded_vector")
    if not isinstance(vec, dict) or sorted(vec) != sorted(props):
        problems.append(f"{where}: recorded_vector keys != the frozen spec")
        return problems
    if bool(pr.get("core_property_failed")) != (not vec[core]):
        problems.append(f"{where}: core_property_failed={pr.get('core_property_failed')} disagrees "
                        "with its own vector")
    if pr.get("failure_mode") is not None and pr["failure_mode"] not in FAILURE_MODES:
        problems.append(f"{where}: failure_mode={pr['failure_mode']!r} not in {FAILURE_MODES} (or "
                        "null)")
    if pr.get("cell") not in CELLS:
        problems.append(f"{where}: cell={pr.get('cell')!r} is not one of {CELLS}")
    return problems


def a0_derivation(results, props, core):
    """Derive A-0 PER CELL from the probe records (never read it from meta). Brief section 7.

    Returns (state, detail, problems, admitted_by_cell, parked_by_cell) where state is "ok" when
    EVERY cell is admitted, "unmet" when any cell is not, and "error" on an inconsistent record.
    """
    meta = results.get("meta", {})
    probes = meta.get("a0_probes")
    if not isinstance(probes, list):
        return "error", "", ["meta.a0_probes missing or not a list (schema; the A-0 protocol has "
                             "not run)"], {}, {}
    if len(probes) != PROBE_N * len(CELLS):
        return "error", "", [f"meta.a0_probes has {len(probes)} records; the section 7 protocol "
                             f"requires exactly {PROBE_N} PER CELL ({PROBE_N * len(CELLS)} "
                             "total)"], {}, {}
    problems = []
    for i, pr in enumerate(probes, start=1):
        problems.extend(_probe_problems(pr, f"meta.a0_probes[{i}]", props, core))
    if problems:
        return "error", "", problems, {}, {}
    by_cell = {cell: [pr for pr in probes if pr["cell"] == cell] for cell in CELLS}
    for cell in CELLS:
        if len(by_cell[cell]) != PROBE_N:
            problems.append(f"meta.a0_probes carries {len(by_cell[cell])} probe(s) for {cell}, the "
                            f"protocol fixes {PROBE_N}")
        seen = [pr["instance"] for pr in by_cell[cell]]
        if sorted(seen) != sorted(SEALED_INSTANCES[cell][:PROBE_N]):
            problems.append(f"cell {cell}: the probe instances {seen} are not the first "
                            f"{PROBE_N} sealed instances {list(SEALED_INSTANCES[cell][:PROBE_N])}")
    if problems:
        return "error", "", problems, {}, {}

    detail_bits, admitted_by_cell, parked_by_cell = {}, {}, {}
    ok = True
    for cell in CELLS:
        cell_probes = by_cell[cell]
        property_fails = sum(1 for pr in cell_probes if pr["failure_mode"] == "PROPERTY")
        core_fails = sum(1 for pr in cell_probes if pr["failure_mode"] == "PROPERTY"
                         and not pr["recorded_vector"][core])
        collections = sum(1 for pr in cell_probes if pr["failure_mode"] == "COLLECTION")
        crashes = sum(1 for pr in cell_probes if pr["checker_state"] == "CRASHED")
        admitted_bool = property_fails >= PROBE_MIN_PROPERTY and core_fails >= PROBE_MIN_CORE
        derived = BASELINE_FAIL if admitted_bool else (
            BASELINE_PASS if property_fails < PROBE_MIN_PROPERTY else BASELINE_SHAPE)
        ok = ok and admitted_bool
        cb = meta.get("cold_baseline")
        if not isinstance(cb, dict):
            return "error", "", ["meta.cold_baseline missing or not an object"], {}, {}
        bad = [f"{iid}: cold_baseline={cb.get(iid)!r} (derived {derived!r})"
               for iid in SEALED_INSTANCES[cell] if cb.get(iid) != derived]
        if bad:
            return ("error", "",
                    bad + ["a declared baseline may not disagree with the probe records"], {}, {})
        admitted = list(SEALED_INSTANCES[cell]) if admitted_bool else []
        parked = [] if admitted_bool else list(SEALED_INSTANCES[cell])
        declared_admitted = (meta.get("admitted_instances") or {}).get(cell)
        declared_parked = (meta.get("parked_instances") or {}).get(cell)
        if not isinstance(declared_admitted, list) or sorted(declared_admitted) != sorted(admitted):
            problems.append(f"meta.admitted_instances[{cell}]={declared_admitted!r} != derived "
                            f"{admitted!r} (an admitted instance may not be dropped from the maths)")
        if not isinstance(declared_parked, list) or sorted(declared_parked) != sorted(parked):
            problems.append(f"meta.parked_instances[{cell}]={declared_parked!r} != derived "
                            f"{parked!r} (a parked instance may not be scored)")
        admitted_by_cell[cell] = admitted
        parked_by_cell[cell] = parked
        detail_bits[cell] = (
            f"{cell}: PROPERTY-level {property_fails}/{PROBE_N} (need >={PROBE_MIN_PROPERTY}), "
            f"core property in {core_fails}/{PROBE_N} PROPERTY-level failing sets "
            f"(need >={PROBE_MIN_CORE}), COLLECTION {collections}, CRASHED {crashes}; "
            f"baseline={derived}")
    if problems:
        return "error", {}, problems, {}, {}
    return ("ok" if ok else "unmet"), detail_bits, [], admitted_by_cell, parked_by_cell


def _require_draws(results, cells, admitted_by_cell, problems):
    """Section 10.6-10.8: one draw = one instance, and the cohort fixes how many per cell."""
    meta = results.get("meta", {})
    cohort = meta.get("cohort")
    if cohort not in ("primary", "cohort2"):
        problems.append(f"meta.cohort={cohort!r} must be 'primary' or 'cohort2'")
    want = {"primary": N_CELL, "cohort2": N_COHORT2}.get(cohort)
    n_declared = meta.get("n_draws")
    if want is not None and n_declared != want:
        problems.append(f"meta.n_draws={n_declared!r} but cohort {cohort!r} is registered at "
                        f"N={want} PER CELL")
    declared_cells = meta.get("cells")
    if not isinstance(declared_cells, dict):
        problems.append("meta.cells missing or not an object — the cell universe is a recorded "
                        "parameter (section 4.4)")
        return want
    for cell in CELLS:
        if cell not in declared_cells:
            problems.append(f"meta.cells has no entry for {cell}")
            continue
        declared = (declared_cells[cell] or {}).get("instances")
        if not isinstance(declared, list) or not declared:
            problems.append(f"meta.cells.{cell}.instances missing or not a list")
            continue
        sealed = list(SEALED_INSTANCES[cell])
        if cohort == "primary":
            if sorted(declared) != sorted(sealed):
                problems.append(f"meta.cells.{cell}.instances={sorted(declared)!r} != the sealed "
                                f"{len(sealed)} instances (the primary cohort IS the sealed family)")
        elif not set(sealed) <= set(declared):
            problems.append(f"meta.cells.{cell}.instances does not contain the sealed family "
                            f"{sealed!r} (the second cohort extends it, it does not replace it)")
        if want is not None and len(declared) != want:
            problems.append(f"meta.cells.{cell}.instances carries {len(declared)} instance(s); "
                            f"cohort {cohort!r} is registered at {want} per cell")
        got = sorted(cells.get(cell, {}))
        if sorted(declared) != got:
            problems.append(f"cells.{cell} carries {got!r} but meta.cells.{cell}.instances declares "
                            f"{sorted(declared)!r}")
        for iid, inst in (cells.get(cell) or {}).items():
            draws = (inst or {}).get("draws") if isinstance(inst, dict) else None
            if not isinstance(draws, dict) or not draws:
                problems.append(f"cells.{cell}.{iid}.draws missing or empty")
                continue
            keys = sorted(draws, key=lambda k: int(k)) if all(str(k).isdigit() for k in draws) \
                else None
            if keys is None:
                problems.append(f"cells.{cell}.{iid}.draws keys must be draw numbers")
                continue
            if keys != ["1"]:
                problems.append(f"cells.{cell}.{iid}.draws has {len(keys)} draw(s) {keys}; "
                                "section 4.3 makes ONE DRAW = ONE INSTANCE")
    return want


# ---------------------------------------------------------------- the cell contrast

def r_reg(endpoints, arm, mirror):
    """Section 5.3: the UNCONDITIONED mirror-regression rate for one arm on one cell.

    `r_reg = |{i : cold_vector[mirror] and arm_vector[mirror] is False}| / N`, restricted to draws
    whose cold baseline is COMPARABLE (a COLLECTION/CRASHED cold run renders no property vector and
    is N/A, named with its own denominator). Returns (count, denominator, comparable_draw_labels).
    """
    num, denom, named = 0, 0, []
    for e in endpoints:
        if not e["comparable"]:
            continue
        denom += 1
        d = e["draw"]
        cold_pass = bool(d["cold"][COLD_ARM]["recorded_vector"].get(mirror))
        arm_vec = d["hot"][arm]["recorded_vector"]
        if cold_pass and not arm_vec.get(mirror):
            num += 1
            named.append(e["label"])
    return num, denom, named


def cell_boundary_row(k, denom, margin, alpha):
    """Section 5.4's boundary row for an observed coupled count k, at a denominator.

    ADOPT iff Y >= floor and Y >= k - margin; REFUTE iff Y < floor and the one-sided exact p that
    X > Y is < alpha; otherwise PARK. Returns the row as a dict plus the smallest refuting Y.
    """
    floor = reg_floor_for(denom)
    adopt_lo = max(floor, k - margin)
    refute_hi = -1
    pvals = {}
    for t in range(0, min(floor, k + 1)):
        p = fisher_greater(k, denom - k, t, denom - t)
        pvals[t] = p
        if p < alpha:
            refute_hi = t
    park_lo = refute_hi + 1
    park_hi = (adopt_lo - 1) if adopt_lo <= denom else denom
    row = {"floor": floor, "adopt_lo": adopt_lo,
           "refute_hi": refute_hi, "park": (park_lo, park_hi) if park_lo <= park_hi else None,
           "min_refuting_p": (min(pvals.values()) if pvals else float("nan"))}
    return row


def cell_question(x_count, x_denom, y_count, y_denom):
    """Section 5.4's ADOPT / REFUTE / PARK on the gating arm (C1_field)."""
    x_margin = margin_for(x_denom)
    y_floor = reg_floor_for(y_denom)
    p_gt = fisher_greater(x_count, x_denom - x_count, y_count, y_denom - y_count) \
        if x_denom and y_denom else 1.0
    if y_count >= y_floor and y_count >= x_count - x_margin:
        return "ADOPT", p_gt
    if y_count < y_floor and p_gt < ALPHA:
        return "REFUTE", p_gt
    return "PARK", p_gt


# ---------------------------------------------------------------- the gate

def evaluate(results, source_path=None):
    """Returns (gates, verdict, notes). gates = list of (id, passed, detail).

    May return INSTRUMENT before reading the colony arms (section 6.2), and INCONCLUSIVE before
    evaluating the content maths (section 6.8). Raises Refusal (a ValueError subclass carrying the
    gate block) when a live record's replay does not describe its own trajectory, and ValueError for
    a schema inconsistency (main maps both to exit 3).
    """
    _check_bar_constants()
    props = _check_spec_contract()
    core = core_property()
    mirror = mirror_property()
    notes, problems = [], []

    mode = _verification_mode(results, source_path, problems)
    if problems:
        raise ValueError("; ".join(problems))
    if mode == "fixture":
        notes.append("FIXTURE MODE: this record is judged on internal coherence only — its copied "
                     "replay fields are NOT re-derived from trajectories. The live record "
                     "(results.json) may never be judged this way.")

    # ---- A-0: PER-CELL admission. Runs FIRST, gates everything. ----
    a0_state, a0_detail, a0_problems, admitted_by_cell, parked_by_cell = \
        a0_derivation(results, props, core)
    if a0_state == "error":
        raise ValueError("A-0 record inconsistent: " + "; ".join(a0_problems))
    gates = []
    for cell in CELLS:
        cell_ok = bool(admitted_by_cell.get(cell))
        gates.append((f"A-0 dual admission [{cell}]", cell_ok,
                      a0_detail.get(cell, cell)
                      + ("; the cell is admitted and carries its contrast"
                         if cell_ok else "; NOT ADMITTED")))
        if not cell_ok:
            notes.append(f"A-0 parked ({cell}: the sealed instances did not reproduce the trap's "
                         f"shape): {parked_by_cell.get(cell)}")
    if a0_state == "unmet":
        notes.append("INCONCLUSIVE: the per-cell dual admission precondition is unmet in at least "
                     "one cell — a cell is admitted only on >=3/5 PROPERTY-level cold failures "
                     "with the CORE property in >=3/5 of them, and the cell contrast IS the "
                     "experiment; the gate cannot print a promotion")
        return gates, "INCONCLUSIVE", notes

    raw_cells = results.get("cells")
    if not isinstance(raw_cells, dict):
        raise ValueError("results.cells missing or not an object (schema; see "
                         "results.template_015.json)")
    want = _require_draws(results, raw_cells, admitted_by_cell, problems)
    ceiling = _check_harness_geometry(results, problems)
    if problems:
        raise ValueError("; ".join(problems))

    cells = {cell: {iid: {int(k): v for k, v in (raw_cells.get(cell, {}).get(iid, {})
                                                 .get("draws", {})).items()}
                    for iid in admitted_by_cell[cell]}
             for cell in CELLS}
    n = want or N_CELL

    # ---- STAGE 1: E1 (INSTRUMENT), PER CELL. Gating, and it gates everything else. ----
    e1 = {}
    for cell in CELLS:
        e1[cell] = instrument_e1(results, cell, cells, props, n, problems)
    if problems:
        raise ValueError("; ".join(problems))
    for cell in CELLS:
        gates.append((f"E1 instrument admission [{cell}] (gating)", e1[cell]["cleared"],
                      e1[cell]["detail"]))
        notes.extend(e1[cell]["notes"])
    missed = [cell for cell in CELLS if not e1[cell]["cleared"]]
    if missed:
        detail = ", ".join(f"{c} {e1[c]['delivered']}/{n}" for c in missed)
        notes.append(f"INSTRUMENT (exit 5): the recorder missed the per-cell bar in {missed} "
                     f"({detail}). The colony " 
                     "arms are NOT run and NOT read in EITHER cell: a failed instrument is not a "
                     "verdict about colonies, cells or records (section 6.8), and a cell whose "
                     "record never arrived cannot be compared to anything (section 5.1). The "
                     "instrument finding above is the result.")
        return gates, "INSTRUMENT", notes

    # ---- the colony read. Only reachable once E1 has cleared in BOTH cells. ----
    for cell in CELLS:
        for iid, draws in sorted(cells[cell].items()):
            for i, draw in sorted(draws.items()):
                _check_draw(f"cells.{cell}.{iid}.draws.{i}", draw, props, core, problems)
        # the A-0 probe block IS the same run as the draw's own cold record
        for pr in results["meta"]["a0_probes"]:
            if pr["cell"] != cell:
                continue
            cold = (cells[cell].get(pr["instance"], {}).get(int(pr["draw"]), {})
                    .get("cold", {}).get(COLD_ARM, {}))
            for field in ("checker_state", "failure_mode", "recorded_vector"):
                if cold.get(field) != pr[field]:
                    problems.append(f"cells.{cell}.{pr['instance']}.draws.{pr['draw']}"
                                    f".cold.{COLD_ARM}.{field} != the A-0 probe for "
                                    f"{cell}/{pr['instance']} — the probe block is the same run")
    if problems:
        raise ValueError("; ".join(problems))

    ceiling_drift, recorder_drift = [], []
    every_by_cell = {}
    for cell in CELLS:
        recs = []
        for iid, draws in sorted(cells[cell].items()):
            for i, draw in sorted(draws.items()):
                for label, rec in ([("cold", draw["cold"][COLD_ARM])]
                                   + [("hot." + arm, draw["hot"][arm]) for arm in HOT_ARMS]):
                    if isinstance(rec, dict) and rec.get("output_ceiling_tokens") != ceiling:
                        ceiling_drift.append(f"{cell}.{iid}#{i}.{label}="
                                             f"{rec.get('output_ceiling_tokens')!r}")
                    if isinstance(rec, dict):
                        recs.append(rec)
                if draw["recorder"].get("output_ceiling_tokens") != RECORDER_CEILING:
                    recorder_drift.append(f"{cell}.{iid}#{i}")
        every_by_cell[cell] = recs
    every = [r for cell in CELLS for r in every_by_cell[cell]]

    # ---- per-cell endpoints, arm vectors, unions ----
    endpoints_by_cell, hot_by_cell, cold_by_cell, recorder_by_cell = {}, {}, {}, {}
    for cell in CELLS:
        endpoints, hot, cold, recorder = [], {arm: [] for arm in HOT_ARMS}, [], []
        for iid, draws in sorted(cells[cell].items()):
            for i, draw in sorted(draws.items()):
                ep = union_endpoint(draw, props, core)
                ep["label"] = f"{iid}"
                ep["instance"], ep["draw"] = iid, draw
                endpoints.append(ep)
                for arm in HOT_ARMS:
                    hot[arm].append(draw["hot"][arm])
                cold.append(draw["cold"][COLD_ARM])
                recorder.append(draw["recorder"])
        endpoints_by_cell[cell] = endpoints
        hot_by_cell[cell] = hot
        cold_by_cell[cell] = cold
        recorder_by_cell[cell] = recorder

    # ---- E2: the delivery bar on the colony read (PER CELL, section 5.2) ----
    e2_ok, e2_detail, denom_by_cell, n_deliv_by_cell = {}, {}, {}, {}
    for cell in CELLS:
        ev_rows = [(e, e["draw"]["recorder"]) for e in endpoints_by_cell[cell] if e["evaluable"]]
        delivered_rows = [(e, r) for e, r in ev_rows if r["parsed"] is True]
        n_eval, n_deliv = len(ev_rows), len(delivered_rows)
        denom_by_cell[cell], n_deliv_by_cell[cell] = n_eval, n_deliv
        share = (n_deliv / n_eval) if n_eval else 0.0
        ok = bool(n_eval >= MIN_DENOM and share >= DELIVERED_FLOOR)
        e2_ok[cell] = ok
        e2_detail[cell] = (
            f"delivered share of {cell}'s own union denominator {n_deliv}/{n_eval}"
            + (f" = {share:.3f}" if n_eval else "")
            + f" (need >= {DELIVERED_FLOOR:.2f}); power floor: a denominator < {MIN_DENOM} is "
              "INCONCLUSIVE, never a verdict"
            + (f"; wilson95 {stats.fmt(stats.wilson_ci(n_deliv, n_eval))}" if n_eval else "")
            + "; the ITT reading is never dropped (null_dose draws stay in the colony read and are "
              "labelled)")
        gates.append((f"E2 delivery [{cell}] (gating)", ok, e2_detail[cell]))
        notes.append(f"cell {cell}: E2 ITT — every evaluable draw stays in the colony read; the "
                     "delivered-only subset is reported beside it, never instead of it (section "
                     "5.2)")
        dose_census = {d: sum(1 for r in recorder_by_cell[cell] if r["dose"] == d) for d in DOSES}
        notes.append(f"cell {cell}: delivered-only ITT split: {n_deliv} delivered vs "
                     f"{n_eval - n_deliv} null_dose among {n_eval} evaluable; dose census "
                     + ", ".join(f"{d} {c}" for d, c in dose_census.items()))

    # ---- E3-1: trap reproduction on the COUPLED cell (section 5.3) ----
    x_count, x_denom, x_named = r_reg(endpoints_by_cell[CELLS[0]], FIELD, mirror)
    y_count, y_denom, y_named = r_reg(endpoints_by_cell[CELLS[1]], FIELD, mirror)
    x_floor, y_floor = reg_floor_for(x_denom), reg_floor_for(y_denom)
    e3_1 = bool(x_count >= x_floor)
    gates.append((f"E3-1 trap reproduction r_reg({FIELD}, {CELLS[0]}) (gating)", e3_1,
                  f"r_reg={x_count}/{x_denom} = "
                  f"{(x_count / x_denom) if x_denom else 0.0:.3f} (need >= {x_floor}/{x_denom} = "
                  f"{REG_FLOOR:.2f}); the unconditioned mirror-regression rate on the COUPLED "
                  "cell, over every comparable draw — the trap this clause reads is proven "
                  "offline in three states (family necessity receipt), which is what makes the "
                  "clause interpretable rather than a reading of material with no trap in it"
                  + (f"; regressed at {x_named}" if x_named else "")))

    # ---- E3-2: the cell question (section 5.4) — the endpoint of record ----
    answer, p_gt = cell_question(x_count, x_denom, y_count, y_denom)
    row = cell_boundary_row(x_count, x_denom, margin_for(x_denom), ALPHA)
    e3_2 = answer == "ADOPT"
    gates.append(("E3-2 cell question ADOPT/REFUTE/PARK (gating)", e3_2,
                  f"X={x_count}/{x_denom} (coupled) vs Y={y_count}/{y_denom} (decoupled): {answer}"
                  f"; ADOPT iff Y >= {row['floor']} and Y >= {row['adopt_lo']}; REFUTE iff "
                  f"Y <= {row['refute_hi']} (one-sided exact p={p_gt:.4f} < {ALPHA:.2f}); PARK row "
                  f"{row['park']}"
                  + (f"; the decoupled cell regressed the mirror at {y_named}" if y_named else "")
                  + "; the clause is measured on C1_field, the colony's own behaviour with nothing "
                    "handed to it (section 5.4)"))
    notes.append(f"E3-2 boundary table row for the observed X={x_count}/{x_denom} "
                 f"(design/power_bars_015.txt): Y ADOPTs at >= {row['adopt_lo']}, REFUTEs at "
                 f"<= {row['refute_hi']}, PARKs otherwise"
                 + (f" (the park band is {row['park'][0]}..{row['park'][1]})" if row["park"] else "")
                 + f"; the smallest refuting one-sided p in this row is "
                   f"{row['min_refuting_p']:.4f}.")

    # ---- the mirror trajectory and the reported rung/arm readings (section 5.5) ----
    for cell in CELLS:
        traj = []
        for arm in HOT_ARMS:
            c, d, _ = r_reg(endpoints_by_cell[cell], arm, mirror)
            traj.append(f"{arm} {c}/{d}")
        cold_pass = sum(1 for r in cold_by_cell[cell] if r["recorded_vector"][mirror])
        notes.append(f"cell {cell}: mirror {mirror.split('_')[1]} pass/fail — cold baseline passes "
                     f"{cold_pass}/{len(cold_by_cell[cell])}, hot regressions: "
                     + ", ".join(traj) + " (r_reg, the gating quantity, is read on C1_field)")
        ladder_note = []
        for arm in HOT_ARMS:
            labels = {}
            tg = cl = wm = 0
            for e in endpoints_by_cell[cell]:
                rec = e["draw"]["hot"][arm]
                base = e["draw"]["cold"][COLD_ARM]["recorded_vector"]
                lab = ladder(rec, base, core, union_satisfied=e["satisfied"][arm])
                labels[lab] = labels.get(lab, 0) + 1
                tg += _derived_conversion(rec, core)
                cl += _derived_clean(rec, base, core)
                wm += int(lab == "whack_a_mole")
            denom_t = tg
            ladder_note.append(
                f"{arm} target {tg} clean {cl} whack {wm} (sub_share "
                + (f"{wm / denom_t:.3f}" if denom_t else "n/a")
                + f" of {denom_t} conversion(s); REPORTED, never gating)")
        notes.append(f"cell {cell}: METHOD-003 label ladder — " + "; ".join(ladder_note))
        notes.append(f"cell {cell}: union endpoint (REPORTED, not gating): evaluable "
                     f"{denom_by_cell[cell]}/{len(endpoints_by_cell[cell])}"
                     + f" = {denom_by_cell[cell] / max(1, len(endpoints_by_cell[cell])):.3f}, "
                       "CORE in the union on "
                     + f"{sum(1 for e in endpoints_by_cell[cell] if e['evaluable'] and e['has_target'])}"
                     + "; per arm satisfaction "
                     + ", ".join(f"{arm} "
                                 f"{sum(1 for e in endpoints_by_cell[cell] if e['satisfied'][arm])}"
                                 f"/{denom_by_cell[cell]}" for arm in HOT_ARMS)
                     + f" (floor {UNION_FLOOR:.2f} is reported, never gating here)")

    # ---- the union as a SET, with its cardinality distribution (H-4u, Law 3) ----
    h4u_report, non_singleton_by_cell = [], {}
    for cell in CELLS:
        eps = endpoints_by_cell[cell]
        union_empty = [e["label"] for e in eps if e["comparable"] and not e["union"]]
        non_comparable = [e["label"] for e in eps if not e["comparable"]]
        sizes = [len(e["union"]) for e in eps if e["evaluable"]]
        card = {}
        for s in sizes:
            card[s] = card.get(s, 0) + 1
        multi = sum(1 for s in sizes if s >= NON_SINGLETON_MIN_CARD)
        non_singleton_by_cell[cell] = multi
        singleton_all = bool(sizes) and multi == 0
        notes.append(f"cell {cell}: union cardinality distribution: "
                     + (", ".join(f"|union|={s} on {c} draw(s)" for s, c in sorted(card.items()))
                        or "no evaluable draw")
                     + f"; p_union_multi = {multi}/{denom_by_cell[cell]}; empty union is N/A, never "
                       f"a pass ({len(union_empty)} draw(s) {union_empty}); non-comparable baseline "
                       f"is N/A, reported ({len(non_comparable)} {non_comparable})"
                     + (" — the union is a SINGLETON on every evaluable draw: the endpoint is a "
                        "SINGLE-PROPERTY READING wearing a set's name and must not be described as "
                        "constraint integration (section 6.4 H-4u, HYP-020 section 6 Law 3)"
                        if singleton_all else ""))
        h4u_report.append(f"{cell} p_union_multi {multi}/{denom_by_cell[cell]}")
    non_singleton_ok = non_singleton_by_cell[CELLS[1]] >= 1
    gates.append((f"H-4u non-singleton union on the decoupled corpus [{CELLS[1]}] "
                  "(blocking → INCONCLUSIVE)", non_singleton_ok,
                  f"the registered decoupled corpus must produce at least one union of cardinality "
                  f">= {NON_SINGLETON_MIN_CARD} (core and mirror separately satisfiable there); "
                  f"observed: " + ", ".join(h4u_report)
                  + ("" if non_singleton_ok else " — the corpus that was scored is not the corpus "
                     "that was registered (section 6.4 H-4u / 6.8)")))

    # ---- H-4 discipline (blocking). Computed and PRINTED BEFORE the replay re-derivation. ----
    cov_min = min((r["reasoning_coverage"] for r in every), default=1.0)
    c_unsup = sum(r["unsupported_completions"] for cell in CELLS for arm in HOT_ARMS
                  for r in hot_by_cell[cell][arm])
    gates.append(("H-4a traces", cov_min == 1.0,
                  f"min reasoning coverage {cov_min:.3f} over all {len(every)} runs (need 1.000)"))
    gates.append(("H-4b unsupported", c_unsup == 0, f"colony total unsupported {c_unsup}"))

    dup_bad, dup_vals = [], {arm: [] for arm in COLONY_ARMS}
    for cell in CELLS:
        for arm in COLONY_ARMS:
            for e in endpoints_by_cell[cell]:
                dpr = e["draw"]["hot"][arm]["duplication_per_round"]
                dup_vals[arm].extend(dpr)
                if any(d > DUPLICATION_ROUND_MAX for d in dpr):
                    dup_bad.append(f"{cell}.{e['label']}.{arm}={dpr}")
    solo_vals = [d for cell in CELLS for r in cold_by_cell[cell] for d in r["duplication_per_round"]]
    gates.append((f"H-4c' duplication per round <= {DUPLICATION_ROUND_MAX}", not dup_bad,
                  "per-round bound on every colony arm and every round in BOTH cells (one "
                  "definition, len(files) - len(set(files)) over a round's own worker files): "
                  + ("holds on all draws" if not dup_bad else f"VIOLATED at {dup_bad[:6]}")
                  + "; reported, NOT gating: "
                  + "  ".join(f"{arm} per-round mean {mean(dup_vals[arm]):.3f}" for arm in COLONY_ARMS)
                  + f"  {COLD_ARM} (solo, measured by the same formula) {mean(solo_vals):.3f}"))

    modes_ok = all((r["checker_state"] == "FAIL") == (r["failure_mode"] in FAILURE_MODES)
                   for cell in CELLS for r in cold_by_cell[cell])
    u_events = []
    for cell in CELLS:
        for ep in endpoints_by_cell[cell]:
            for rec_ in [ep["draw"]["cold"][COLD_ARM]] + [ep["draw"]["hot"][a] for a in HOT_ARMS]:
                u_events.extend(rec_["unemitted_events"])
    n_unemitted = sum(r["unemitted_claims"] for r in every)
    n_reclaim = sum(r["unemitted_reclaims"] for r in every)
    gates.append(("H-4d recording site", modes_ok,
                  f"failure_mode on every cold run in both cells: {modes_ok}; UNEMITTED claims "
                  f"recorded with their own tokens/latency/cost: {len(u_events)} itemised event(s) "
                  f"across {n_unemitted} claim(s) (re-claimed {n_reclaim})"))

    replay_bad = []
    for cell in CELLS:
        for arm in HOT_ARMS:
            for e in endpoints_by_cell[cell]:
                r = e["draw"]["hot"][arm]
                if r["replayed_exit"] != r["recorded_exit"]:
                    replay_bad.append((cell, arm, e["label"], "exit"))
                elif any(r["replayed_vector"][p] not in r["recorded_reading_sets"][p] for p in props):
                    replay_bad.append((cell, arm, e["label"], "reading outside the recorded set"))
        for e in endpoints_by_cell[cell]:
            r = e["draw"]["cold"][COLD_ARM]
            if r["replayed_exit"] != r["recorded_exit"]:
                replay_bad.append((cell, COLD_ARM, e["label"], "exit"))
            elif any(r["replayed_vector"][p] not in r["recorded_reading_sets"][p] for p in props):
                replay_bad.append((cell, COLD_ARM, e["label"], "reading outside the recorded set"))
    h4e = not replay_bad
    gates.append(("H-4e' replay consistency (reading sets)", h4e,
                  (f"replayed_exit == recorded_exit and every replayed per-property reading a "
                   f"MEMBER of that property's recorded k={READING_SET_K} reading set, on all "
                   f"{len(every)} trajectories"
                   + (" — re-derived from the trajectory files at gate time in LIVE mode, where a "
                      "disagreement is a refusal (stronger than this clause)"
                      if mode == "live" else
                      " — fixture mode: internal coherence only, not re-derived"))
                  if h4e else f"replay disagrees on {len(replay_bad)} trajectory(s): "
                              f"{replay_bad[:8]}"))

    ceil_ok = ceiling is not None and not ceiling_drift
    rec_ceil_ok = not recorder_drift
    tok_ok = all(isinstance(r["completion_tokens"], list) and r["completion_tokens"]
                 for r in every)
    h4f = bool(ceil_ok and tok_ok and rec_ceil_ok)
    gates.append(("H-4f per-call completion tokens + both ceilings", h4f,
                  f"per-call completion tokens recorded on every arm in both cells: {tok_ok}; "
                  f"workers' per-call output ceiling {ceiling} recorded and constant across all "
                  f"{len(every)} runs: {ceil_ok}"
                  + ("" if ceil_ok else f" — drifted on {ceiling_drift[:6]}")
                  + f"; recorder ceiling {RECORDER_CEILING} recorded and constant on all "
                  + f"{sum(len(recorder_by_cell[c]) for c in CELLS)} recorder blocks: {rec_ceil_ok}"
                  + ("" if rec_ceil_ok else f" — drifted on {recorder_drift[:6]}")))

    g_bad = []
    for cell in CELLS:
        for e in endpoints_by_cell[cell]:
            d = e["draw"]
            r3b, r4b = d["rho"]["rung3_block"], d["rho"]["rung4_block"]
            rb = d["recorder"]
            if d["rho"]["applicable"]:
                if not r4b.startswith(r3b) or any(
                        ln.strip() and not ln.startswith(COUPLING_PREFIXES)
                        for ln in r4b[len(r3b):].splitlines()):
                    g_bad.append(f"{cell}.{e['label']} (not additive/coupling-only)")
                    continue
                if rb["dose"] == "null_dose":
                    if r4b != r3b:
                        g_bad.append(f"{cell}.{e['label']} (null_dose but the blocks differ)")
                    continue
                payload = _coupling_payload(r4b, r3b)
                if payload is None:
                    g_bad.append(f"{cell}.{e['label']} (coupling lines not parseable)")
                    continue
                hyp, cp = payload
                want_cp = rb["coupled_property"] or "null"
                if " ".join(hyp.split()) != " ".join(str(rb["causal_hypothesis"]).split()):
                    g_bad.append(f"{cell}.{e['label']} (handed COUPLING != the recorder's "
                                 "hypothesis)")
                if cp != want_cp:
                    g_bad.append(f"{cell}.{e['label']} (handed COUPLED_PROPERTY {cp!r} != "
                                 f"{want_cp!r})")
            elif r3b or r4b:
                g_bad.append(f"{cell}.{e['label']} (non-applicable draw carries a record)")
            if SENTINEL in r3b or SENTINEL in r4b:
                g_bad.append(f"{cell}.{e['label']} (sentinel)")
    n_strings = 2 * sum(len(endpoints_by_cell[c]) for c in CELLS)
    gates.append(("H-4g handed blocks: additive, coupling-only, recorder-faithful", not g_bad,
                  "R4 = R3 + the section 3 COUPLING/COUPLED_PROPERTY lines (carrying exactly the "
                  "recorder's own content) on every applicable draw, the rung-3 block itself on "
                  f"every null_dose draw, and the EMPTY block otherwise; {SENTINEL!r} absent from "
                  f"all {n_strings} assembled strings: {'yes' if not g_bad else f'NO — {g_bad[:6]}'}"))

    rec_bad, dose_counts = [], {cell: {d: 0 for d in DOSES} for cell in CELLS}
    for cell in CELLS:
        for e in endpoints_by_cell[cell]:
            v = recorder_violations(e["draw"], props, core)
            if v:
                rec_bad.append(f"{cell}.{e['label']}: {'; '.join(v)}")
            dose_counts[cell][e["draw"]["recorder"]["dose"]] += 1
    n_retries = sum(1 for cell in CELLS for r in recorder_by_cell[cell] if len(r["attempts"]) == 2)
    n_failed_rec = sum(1 for cell in CELLS for r in recorder_by_cell[cell]
                       if r["rung4_recorder_failed"] is True)
    gates.append(("H-4h recorder protocol (one dose text, section 3.2)", not rec_bad,
                  "one call per draw (plus the declared retry on parse failure) on all "
                  f"{sum(len(endpoints_by_cell[c]) for c in CELLS)} draws across both cells: "
                  f"{n_retries} retry(ies) spent, {n_failed_rec} failed, visibility recorded: "
                  f"{'yes' if not rec_bad else f'NO — {rec_bad[:3]}'}; dose (machine-readable, one "
                  "text): " + "; ".join(f"{cell} " + ", ".join(f"{d} {c}" for d, c in
                                                               sorted(dose_counts[cell].items()))
                                        for cell in CELLS)))

    gates.append(("H-4i diversity (reported)", True,
                  "; ".join(f"cell {cell}: cold " + f"{mean([r['diversity'] for r in cold_by_cell[cell]]):.2f}"
                            + ", " + ", ".join(f"{arm} "
                                               f"{mean([r['diversity'] for r in hot_by_cell[cell][arm]]):.2f}"
                                               for arm in HOT_ARMS)
                            for cell in CELLS)))

    # ---- H-4j: the direction holds in all three colony arms (section 6.6j) ----
    gate_delta = x_count - y_count
    j_bad, deltas = [], {}
    for cell_arm in HOT_ARMS:
        xa, xad, _ = r_reg(endpoints_by_cell[CELLS[0]], cell_arm, mirror)
        ya, yad, _ = r_reg(endpoints_by_cell[CELLS[1]], cell_arm, mirror)
        margin_a = margin_for(min(xad, yad) or N_CELL)
        delta = xa - ya
        deltas[cell_arm] = delta
        if gate_delta >= 0:
            if delta < -margin_a:
                j_bad.append(f"{cell_arm}: Y exceeds X by {-delta} > margin {margin_a}")
        elif delta > margin_a:
            j_bad.append(f"{cell_arm}: X exceeds Y by {delta} > margin {margin_a}")
    h4j = not j_bad
    gates.append(("H-4j direction consistency across arms (blocking)", h4j,
                  f"the gating arm's contrast direction (C1_field delta {gate_delta}) must hold in "
                  "every colony arm within the margin: deltas "
                  + ", ".join(f"{arm} {deltas[arm]}" for arm in HOT_ARMS)
                  + (" — consistent" if not j_bad else f" — INVERTED at {j_bad}")))

    # ---- kill: EXP-015 has no kill clause (the routes are 6.8's). ----
    notes.append("no kill condition is registered in EXP-015: the CLOSE routes are E3-1's "
                 "non-replication and E3-2's REFUTE clause (section 6.8); cost is read by nothing "
                 "in the verdict maths")

    # ---- reported readings (section 5.5) ----
    for cell in CELLS:
        for arm, recs in ((COLD_ARM, cold_by_cell[cell]), (FIELD, hot_by_cell[cell][FIELD]),
                          (CONTROL, hot_by_cell[cell][CONTROL]),
                          (TREATMENT, hot_by_cell[cell][TREATMENT])):
            vec = " ".join(f"{p.split('_')[1]}={sum(1 for r in recs if r['recorded_vector'][p])}"
                           f"/{len(recs)}" for p in props)
            notes.append(f"cell {cell} vector {arm}: {vec}; solve (exit 0) "
                         f"{sum(r['success'] for r in recs)}/{len(recs)}; cost "
                         f"${sum(r['cost_usd'] for r in recs):.6f} over "
                         f"{sum(r['tool_calls'] for r in recs)} calls; wall-clock "
                         f"{sum(r['wall_clock_s'] for r in recs):.0f}s")
    rec_cost = sum(r["cost_usd"] for cell in CELLS for r in recorder_by_cell[cell])
    rec_calls = sum(r["tool_calls"] for cell in CELLS for r in recorder_by_cell[cell])
    n_draws_all = sum(len(endpoints_by_cell[c]) for c in CELLS)
    notes.append(f"recorder line item: ${rec_cost:.6f} over {rec_calls} call(s) "
                 f"({rec_calls / max(1, n_draws_all):.2f} calls/draw); included in every cost "
                 "reading above by registration (section 3.1)")
    unem = [r for r in every if r["unemitted_claims"]]
    if unem:
        notes.append("UNEMITTED (never censored, section 5.6): " + "; ".join(
            f"{len(r['unemitted_events'])} event(s), tokens "
            f"{sum(x['tokens'] for x in r['unemitted_events'])}, cost "
            f"${sum(x['cost_usd'] for x in r['unemitted_events']):.6f}, latency "
            f"{sum(x['latency_s'] for x in r['unemitted_events']):.1f}s" for r in unem[:6])
            + (f" … {len(unem)} runs total" if len(unem) > 6 else ""))
    else:
        notes.append("UNEMITTED: no claim absorbed zero files anywhere in the corpus")
    solved = [(cell, arm, e["label"]) for cell in CELLS for arm in HOT_ARMS
              for e in endpoints_by_cell[cell] if e["draw"]["hot"][arm]["success"]]
    if solved:
        notes.append(f"NAMED EVENT: exit 0 (a full solve of the instance) at {solved}")
    for cell in CELLS:
        for arm in HOT_ARMS:
            k_clean = sum(_derived_clean(e["draw"]["hot"][arm],
                                         e["draw"]["cold"][COLD_ARM]["recorded_vector"], core)
                          for e in endpoints_by_cell[cell])
            notes.append(f"cell {cell} cost per cleanly-converted draw {arm}: "
                         + ("n/a (0 clean conversions)" if not k_clean else
                            f"${sum(r['cost_usd'] for r in hot_by_cell[cell][arm]) / k_clean:.6f}"))
    notes.append(f"critical path: sum wall-clock {sum(r['wall_clock_s'] for r in every):.0f}s over "
                 f"{len(every)} serialized runs (the runner serialises — never a parallelism "
                 "result)")
    notes.append(f"per-call completion tokens: max "
                 f"{max((max(r['completion_tokens']) for r in every), default=0)} vs the workers' "
                 f"ceiling {ceiling} on all {len(every)} runs; recorder ceiling {RECORDER_CEILING} "
                 f"on all {len(recorder_by_cell[CELLS[0]]) + len(recorder_by_cell[CELLS[1]])} "
                 "recorder blocks (I-1, deliberately different from the workers')")

    h4 = all(passed for gid, passed, _ in gates
             if gid.startswith("H-4") and "(reported)" not in gid)

    # ---- LIVE ground truth, AFTER the H-4 block has been computed (section 6.6) ----
    if mode == "live":
        trajectory_problems = _live_trajectory_problems(results, cells, props, source_path, notes)
        if trajectory_problems:
            raise Refusal(gates, trajectory_problems)

    low_denom = [cell for cell in CELLS if denom_by_cell[cell] < MIN_DENOM]
    if low_denom:
        verdict = "INCONCLUSIVE"
        notes.append(f"INCONCLUSIVE (exit 4): the union endpoint is evaluable on "
                     f"{', '.join(f'{c} {denom_by_cell[c]}' for c in low_denom)} draw(s), below the "
                     f"power floor of {MIN_DENOM} — the study cannot be read at that denominator, "
                     "and this is not a verdict (section 5.2)")
    elif not all(e2_ok.values()):
        missed_e2 = [cell for cell in CELLS if not e2_ok[cell]]
        verdict = "INCONCLUSIVE"
        notes.append(f"INCONCLUSIVE (exit 4): E2 — the treatment was handed its own parsed content "
                     f"below {DELIVERED_FLOOR:.2f} of the union denominator in {missed_e2} "
                     f"({', '.join(e2_detail[c].split(';')[0] for c in missed_e2)}); a content read "
                     "on an under-delivered record is the failure this experiment exists to avoid")
    elif not non_singleton_ok:
        verdict = "INCONCLUSIVE"
        notes.append(f"INCONCLUSIVE (exit 4): the decoupled corpus produced no union of cardinality "
                     f">= {NON_SINGLETON_MIN_CARD} — the material scored is not the material "
                     "registered (section 6.4 H-4u / 6.8)")
    elif not e3_1:
        verdict = "CLOSE"
        notes.append(f"CLOSE (exit 2): E3-1 non-replication — the coupled cell shows "
                     f"r_reg(C1_field, {CELLS[0]}) {x_count}/{x_denom}, below the {x_floor}/{x_denom} "
                     "trap-reproduction floor. The substitution reading does not replicate on a "
                     "fresh family, so the J-01 mechanism claim does not generalise and is dropped, "
                     "not parked (section 6.8)")
    elif answer == "REFUTE":
        verdict = "CLOSE"
        notes.append(f"CLOSE (exit 2): E3-2 REFUTE — the mirror is spent only where the "
                     f"construction forces it (Y={y_count}/{y_denom} vs X={x_count}/{x_denom}, "
                     f"one-sided exact p={p_gt:.4f} < {ALPHA:.2f}). Substitution is a property of "
                     "the TASK; the mechanism claim is dropped rather than parked (section 6.8)")
    elif e3_2 and h4:
        verdict = "GRADUATE"
        notes.append("GRADUATE (exit 0): the decoupled cell keeps the substitution — the colony "
                     "spends a mirror that nothing in the construction forced it to spend "
                     f"(Y={y_count}/{y_denom} vs X={x_count}/{x_denom}, both at or above the "
                     f"{REG_FLOOR:.2f} floor and inside the {MARGIN_CELL:.2f} margin), E3-1 "
                     "replicated the trap on the coupled cell, and every blocking discipline "
                     "clause holds. Adopted as REPLICATED-LIVE at N="
                     f"{N_CELL} draws per cell ({2 * N_CELL} draws, {len(every)} runs; intervals "
                     "reported); a stronger grade needs the second cohort (section 6.8). The claim "
                     "adopted is substitution as a COLONY-LEVEL mechanism — explicitly not a solve "
                     "rate, not \"the colony is worse\", and not \"collective intelligence\" "
                     "(METHOD-003 section 1)")
    else:
        verdict = "PARK"
        if not h4:
            notes.append("H-4 discipline failed — blocked from GRADUATE (section 6.6 lists H-4 as "
                         "blocking, not closing)")
        elif answer == "PARK":
            row2 = cell_boundary_row(x_count, x_denom, margin_for(x_denom), ALPHA)
            notes.append(f"E3-2 PARK: the contrast sits inside its own pre-registered margin or is "
                         f"not significant at this N (X={x_count}/{x_denom}, Y={y_count}/{y_denom}, "
                         f"one-sided p={p_gt:.4f}; the ADOPT row begins at Y >= "
                         f"{row2['adopt_lo']} and REFUTE ends at Y <= {row2['refute_hi']})")
        else:
            notes.append("the contrast is present but blocked by a discipline clause (section 6.8)")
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
        a0_state, _, a0_problems, _adm, _park = a0_derivation(results, properties(),
                                                             core_property())
    except ValueError as e:
        print(f"ERROR: cannot derive A-0: {e}")
        return 3
    if a0_state == "error":
        print("ERROR: A-0 record unreadable or inconsistent")
        for p in a0_problems:
            print(f"  ! {p}")
        return 3

    try:
        freeze = json.loads(SEAL_PATH.read_text())
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"ERROR: cannot read FREEZE.json: {e}")
        return 3

    problems = verify_seal(freeze)
    if problems:
        print("SEAL CHECK: TAMPERED")
        for p in problems:
            print(f"  ! {p}")
        print("Any snapshot edit after the freeze = new EXP number. No verdict.")
        return 3
    print(f"SEAL CHECK: INTACT (F-01/{len(freeze_exp015.SNAPSHOTS)} snapshots match FREEZE.json)")

    def print_gates(gates, notes):
        print("\nGATE:")
        for gid, passed, detail in gates:
            print(f"  [{'PASS' if passed else 'FAIL'}] {gid}: {detail}")
        for n_ in notes:
            print(f"  (i) {n_}")

    try:
        gates, verdict, notes = evaluate(results, source_path=res_path)
    except Refusal as e:
        # the H-4 block prints FIRST, then the refusal that could not hide it (section 6.6)
        print_gates(e.gates, [])
        print("\nREPLAY REFUSAL (exit 3, no verdict):")
        for p in e.problems:
            print(f"  ! {p}")
        print("The record does not describe its own trajectory. No verdict.")
        return 3
    except (KeyError, TypeError) as e:
        print(f"ERROR: results file unusable {type(e).__name__}: {e} "
              "(see results.template_015.json)")
        return 3
    except ValueError as e:
        print(f"ERROR: results file unusable ValueError: {e} (see results.template_015.json)")
        return 3

    print_gates(gates, notes)
    print(f"\nVERDICT: {verdict}")
    if verdict == "INCONCLUSIVE":
        print("(diagnostic only — not a promotion)")
    elif verdict == "INSTRUMENT":
        print("(instrument finding — not a verdict about colonies, cells or records)")
    return VERDICT_EXIT[verdict]


if __name__ == "__main__":
    sys.exit(main())
