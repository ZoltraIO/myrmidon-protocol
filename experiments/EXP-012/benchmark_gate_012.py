"""EXP-012 promotion gate. Keeper: evaluates the A-0 dual-admission precondition,
H-1 (gating), H-2 (reported), H-4 (blocking discipline), the kill condition and the
refutation route, and prints GRADUATE / PARK / CLOSE / INCONCLUSIVE.

Pre-registered gate: every threshold below is byte-identical to
experiments/EXP-012/brief.md section 6 (committed 2026-09-12, before any live call).
The order of evaluation is part of the registration. Per LAB_RULES section 9, editing
this verdict math after results exist needs sign-off.

WHAT IS NEW IN EXP-012 (all pre-results, by design rather than by post-hoc edit):
  * the unit of analysis is a DRAW, not a task: N draws of one frozen snapshot family
    (J-01/attempt-2), each draw carrying one cold source (A_cold, which is also that
    draw's rho source) and three hot arms (A_R1, C_single_R1, C_react_R1);
  * the primary endpoint is CORE CONVERSION -- the fraction of draws whose final state
    passes test_iii_transient_failure_still_commits_once -- not the exit-0 solve rule,
    which stays the unchanged *success* rule and is reported alongside (brief section 6.2);
  * A-0 (brief section 6.1) is a DUAL admission: >=3 of the 5 probe draws' cold solo runs
    must be PROPERTY-level FAILs AND the core property must be in >=3 of those failing
    sets. A COLLECTION failure, a PASS or a CRASHED checker run does not count;
  * failure_mode is classified AT THE RECORDING SITE and the verdict-evidence guard is
    intact: no checker token = CRASHED evidence, never a FAIL (EXP-011 AMEND-001), and the
    field is null on every PASS/CRASHED run because it is recorded only for a token-verified
    FAIL (a FAIL that carries no mode fails H-4d, it does not error the gate);
  * H-4e (replay consistency) is a BLOCKING clause, and in a LIVE record it is enforced as an
    INTEGRITY check with the trajectory files as ground truth: every scored record must name the
    trajectory it was read from (`rec['traj']` = file + sha256), the file must hash to that
    digest, and scripts/diag_exp012.py must RE-RUN on the sealed snapshot and reproduce the
    record's exit, token, vector and failure_mode. A missing file, a changed file, a forged
    vector or a trajectory scored out of position is exit 3, never a verdict -- the gate does
    not trust the copied `recorded_*`/`replayed_*` fields it is handed (issue-0002). A record
    that declares itself a FIXTURE (`meta.verification_mode='fixture'` + a top-level `_fixture`
    marker, and no trajectory provenance) is judged on its internal coherence only, and that
    mode is refused for a file named results.json;
  * integrity invariants that are not gate clauses -- an inconsistent record is a schema
    error (exit 3), never a verdict: declared sets must equal derived sets (carried from
    EXP-010/011), rho must be the draw's own cold failure vector (extracted, never
    authored), the handed record must be byte-identical across the three hot arms of a
    draw, and each of draws 1-5's cold record must agree with its meta.a0_probes[] entry.

Reads:
  experiments/EXP-012/results.json        (live-run records; schema in results.template_012.json)
  experiments/EXP-012/tasks/FREEZE.json   (snapshot seal, written by scripts/freeze_exp012.py)
  experiments/EXP-012/tasks/J-01/attempt-2/check/spec_j1a2.py  (property ids, read-only)

Does:
  1. Verifies the seal: re-hashes J-01/attempt-2 with the keeper's own exclusion rules
     (imported from scripts/freeze_exp012.py, single source of truth). Any mismatch ->
     TAMPERED, no verdict.
  2. Evaluates A-0 (dual admission) over the probe records, then H-1, H-2, H-4 and
     reports the per-property vectors, the solve rate, the rho-named rate, latency,
     UNEMITTED counts and the restricted (PROPERTY-source-only) reading.
  3. Reports the kill condition and the refutation route.

Verdict mapping (brief section 6.5):
  A-0 unmet                              -> INCONCLUSIVE (exit 4; a diagnostic, never a pass)
  kill tripped OR refuted                -> CLOSE (exit 2)
  H-1 and H-4 hold                       -> GRADUATE (exit 0)
  otherwise                              -> PARK (exit 1)
Exit codes: 0 GRADUATE, 1 PARK, 2 CLOSE, 3 TAMPERED-or-ERROR, 4 INCONCLUSIVE.

H-4 is blocking (it can withhold a GRADUATE, it cannot force a CLOSE). H-2 is reported.
This script judges runs; it never runs tasks, never writes hill state.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
EXP = LAB / "experiments" / "EXP-012"
TASKS = EXP / "tasks"

# --- Pre-registered constants (brief section 6; sign-off required to change) ---
CONV_PROPERTY = "test_iii_transient_failure_still_commits_once"   # section 6.2, the lead
CONV_FLOOR = 0.30          # section 6.3 H-1: p_conv(C_single_R1) >= 0.30
ALPHA = 0.05               # section 6.3 H-1: one-sided exact p < 0.05
PROBE_N = 5                # section 6.1: the first five draws' cold solo runs
PROBE_MIN_PROPERTY = 3     # section 6.1: >=3/5 PROPERTY-level FAILs
PROBE_MIN_CORE = 3         # section 6.1: the core property in >=3/5 failing sets
KILL_TOLERANCE = 0.15      # section 6.3 kill: cost drift < 15 % means "moves nothing"
N_PRIMARY = 15             # section 8: HYP-015 section 3 floor, the scored primary
N_COHORT2 = 30             # section 8: pre-authorized second cohort ceiling
COLD_ARM = "A_cold"
HOT_ARMS = ("A_R1", "C_single_R1", "C_react_R1")
COLONY_ARMS = ("C_single_R1", "C_react_R1")     # unsupported-completion scope
TREATMENT = "C_single_R1"                       # the gating arm (the lead)
CONTROL = "A_R1"                                # the reason-alone control
REACT = "C_react_R1"                            # HYP-014 section 4's knob (reported)
BASELINE_FAIL = "FAIL"        # A-0 admitted: the dual precondition holds
BASELINE_PASS = "PASS"        # A-0 parked: fewer than 3/5 are PROPERTY-level FAILs
BASELINE_SHAPE = "SHAPE_UNMET"  # A-0 parked: >=3/5 PROPERTY but the core shape is absent
BASELINE_VALUES = (BASELINE_FAIL, BASELINE_PASS, BASELINE_SHAPE)
# failure_mode is recorded ONLY for token-verified FAILs (brief section 3.2). A PASS or a
# CRASHED run records null there -- the guard state keeps its own field, checker_state.
FAILURE_MODES = ("PROPERTY", "COLLECTION")
SPEC_REL = "check/spec_j1a2.py"                 # frozen property ids live here
VERDICT_EXIT = {"GRADUATE": 0, "PARK": 1, "CLOSE": 2, "INCONCLUSIVE": 4}
# A record must DECLARE which it is (issue-0002): 'live' records prove their trajectory
# provenance and are re-replayed at gate time; 'fixture' records (top-level `_fixture` marker,
# no trajectory provenance) are judged on internal coherence, and that mode may never be
# claimed by the live record file itself.
VERIFICATION_MODES = ("live", "fixture")

# Cost semantics: reported per arm, never a gate (EXP-012's endpoint is conversion).
# Only the kill condition reads cost, and it reads it as drift, not as a ratio.
REC_FIELDS = ("checker_state", "checker_token", "checker_exit", "success", "conversion",
              "recorded_exit", "recorded_vector", "replayed_exit",
              "replayed_vector", "cost_usd", "tool_calls", "rounds", "wall_clock_s",
              "useful_artifacts_per_s", "reasoning_coverage", "duplication",
              "unsupported_completions", "diversity", "unemitted_claims",
              "unemitted_reclaims")

sys.path.insert(0, str(LAB / "scripts"))
sys.path.insert(0, str(LAB / "evaluations"))
sys.path.insert(0, str(EXP / "design"))
import freeze_exp012  # noqa: E402  (keeper of the seal + exclusion rules)
import stats  # noqa: E402          (Wilson / Clopper-Pearson intervals)
import power_bars as pb  # noqa: E402  (the ONE implementation of the exact test)
import diag_exp012  # noqa: E402    (the replay instrument H-4e gates on)

fisher_greater = pb.fisher_greater

# The task universe is the SEALED SNAPSHOT SET, never a hardcoded pair.
SNAPSHOT_IDS = tuple(dict.fromkeys(s.split("/")[0] for s in freeze_exp012.SNAPSHOTS))
TASK_IDS = SNAPSHOT_IDS   # back-compat alias (fixture verifier prints it)


def properties():
    """The five property node ids, in spec order, read from the FROZEN spec.

    Deriving them (rather than typing them) means the vector can never drift from the
    checker that renders it. Read-only; no pytest, no network.
    """
    src = (TASKS / freeze_exp012.SNAPSHOTS[0] / SPEC_REL).read_text()
    names = re.findall(r"^def (test_\w+)", src, flags=re.M)
    if len(names) != 5:
        raise ValueError(f"frozen spec {SPEC_REL} declares {len(names)} properties, expected 5")
    return names


def _check_bar_constants():
    """The gate's bar and the design artifact's bar are the same bar, or this refuses."""
    if (CONV_FLOOR, ALPHA) != (pb.CONV_FLOOR, pb.ALPHA):
        raise ValueError("gate bar constants disagree with design/power_bars.py: "
                         f"gate ({CONV_FLOOR}, {ALPHA}) vs design "
                         f"({pb.CONV_FLOOR}, {pb.ALPHA}) — refusing to judge")


# ---------------------------------------------------------------- seal check

def verify_seal(freeze):
    """Re-hash frozen snapshots, compare to FREEZE.json. Returns list of problems."""
    problems = []
    for snap in freeze_exp012.SNAPSHOTS:
        try:
            _, dh = freeze_exp012.digest_dir(TASKS / snap)
        except FileNotFoundError:
            problems.append(f"{snap}: directory missing")
            continue
        if dh != freeze["snapshots"][snap]["hash"]:
            problems.append(f"{snap}: hash mismatch (snapshot edited after freeze?)")
    return problems


# ---------------------------------------------------------------- record integrity

def _derived_conversion(rec):
    """The section 6.2 endpoint, derived from the record's own rendering.

    A conversion needs a checker-RENDERED final state (PASS or FAIL: a token-verified
    run) whose frozen-checker vector passes the core property. A CRASHED run renders no
    verdict, so it can never convert (the EXP-011 AMEND-001 guard).
    """
    return int(rec["checker_state"] in ("PASS", "FAIL") and bool(rec["recorded_vector"][CONV_PROPERTY]))


def _check_record(where, rec, props, problems):
    """Coherence of one draw record. Anything inconsistent is a schema error (exit 3).

    failure_mode semantics (brief section 3.2): recorded ONLY for a token-verified FAIL, so
    a PASS or CRASHED run records null there. A MISSING mode on a FAIL is not a schema
    error -- it is H-4d's discipline clause, which parks the experiment rather than
    erroring out. A COLLECTION run renders no per-property result, so its vector records
    no property as passing (all false) and it can never convert.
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
                        f"value {_derived_conversion(rec)} (core property "
                        f"{CONV_PROPERTY} in the recorded vector)")
    for field in ("unemitted_claims", "unemitted_reclaims"):
        if not isinstance(rec[field], int) or rec[field] < 0:
            problems.append(f"{where}: {field}={rec[field]!r} must be an int >= 0 "
                            "(UNEMITTED accounting is recorded, never inferred)")


def _check_draw(where, draw, props, problems):
    for k in ("rho", "cold", "hot"):
        if k not in draw:
            problems.append(f"{where}: missing '{k}' block")
            return
    rho = draw["rho"]
    cold = draw["cold"].get(COLD_ARM)
    if cold is None:
        problems.append(f"{where}: missing cold arm {COLD_ARM}")
        return
    for field in ("applicable", "properties", "assertion", "sentinel_absent",
                  "handed_record_hash"):
        if field not in rho:
            problems.append(f"{where}.rho: missing '{field}'")
            return
    if rho["sentinel_absent"] is not True:
        problems.append(f"{where}.rho: the 'Injected failure' sentinel is not asserted absent "
                        "— refusing to score a leaky handed record")
    _check_record(f"{where}.cold.{COLD_ARM}", cold, props, problems)
    if not all(f in cold and cold[f] is not None for f in REC_FIELDS):
        return   # an unusable cold record cannot be used to check rho extraction
    # rho is EXTRACTED from this draw's own cold source (section 5), never authored.
    # Vector keys are the frozen spec's bare node names (what the replay instrument
    # recovers); the handed record names them as pytest node ids, section 5's form.
    expected = ([f"{SPEC_REL}::{p}" for p in props if not cold["recorded_vector"][p]]
                if cold["failure_mode"] == "PROPERTY" else [])
    if list(rho["properties"]) != expected:
        problems.append(f"{where}.rho.properties={rho['properties']!r} != the cold source's own "
                        f"failing vector {expected!r} (rho must be extracted, not authored)")
    applicable = cold["failure_mode"] == "PROPERTY"
    if bool(rho["applicable"]) != applicable:
        problems.append(f"{where}.rho.applicable={rho['applicable']} but the cold source's "
                        f"failure_mode is {cold['failure_mode']!r}")
    if not applicable and rho["properties"]:
        problems.append(f"{where}.rho: a draw with no PROPERTY-level cold failure carries an "
                        "empty record, by section 5")
    if not isinstance(rho["assertion"], str) or len(rho["assertion"]) > 240:
        problems.append(f"{where}.rho.assertion must be a string <= 240 chars")
    elif applicable and not rho["assertion"]:
        problems.append(f"{where}.rho.assertion is empty on an applicable draw")
    # the handed record is byte-identical across the three hot arms (section 5)
    hashes = set()
    for arm in HOT_ARMS:
        rec = draw["hot"].get(arm)
        if rec is None:
            problems.append(f"{where}: missing hot arm {arm}")
            continue
        _check_record(f"{where}.hot.{arm}", rec, props, problems)
        if rec.get("handed_record_hash") != rho["handed_record_hash"]:
            problems.append(f"{where}.hot.{arm}: handed_record_hash differs from the draw's rho "
                            "hash — the record must be identical across arms 1-3")
        hashes.add(rec.get("handed_record_hash"))
    if len(hashes) > 1:
        problems.append(f"{where}: hot arms carry {len(hashes)} different handed records")


def _verification_mode(results, source_path, problems):
    """live | fixture — DECLARED, never assumed (issue-0002).

    A live record must prove its trajectories (see `_live_trajectory_problems`); a fixture record
    must say so with a top-level `_fixture` marker and must carry no trajectory provenance. The
    live record file may never be judged in fixture mode, and a live record may not carry a
    fixture marker: a mode that is claimed rather than declared is a schema error (exit 3).
    """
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
    """H-4e's ground truth (issue-0002): re-derive every LIVE record from its own trajectory.

    For every scored record (the cold arm and the three hot arms of every draw) the record must
    name the trajectory it was read from (`rec['traj'] = {file, sha256}`), the file must live in
    the experiment's trajectory store and hash to that digest, the trajectory's own position
    metadata must match where it is scored, and a FRESH run of the replay instrument on the
    sealed snapshot must reproduce the record's exit, token, vector and failure_mode. Any
    missing file, changed file, out-of-position trajectory or disagreement is returned as a
    problem, which `evaluate` turns into exit 3 — never a verdict.

    `meta.trajectory_root` is honored ONLY for a harness record that itself lives outside the
    lab tree and points at a store outside the lab tree, so a lab record can never redirect its
    own provenance; the override is reported in the notes when used.
    """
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

    attempt = freeze_exp012.SNAPSHOTS[0].split("/", 1)[1]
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
                pos = traj.get("exp012") or {}
                if pos and (pos.get("arm") != arm or pos.get("draw") != draw_no):
                    problems.append(f"tasks.{tid}.{label}: trajectory {tr['file']} says arm/draw "
                                    f"{pos.get('arm')!r}/{pos.get('draw')!r} — it is being "
                                    f"scored at {arm}/{draw_no}")
                    continue
                fresh = diag_exp012.replay(traj, task_src)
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
                     f"sealed snapshot and matched (exit, token, vector, failure_mode) at gate "
                     "time — H-4e's ground truth, not the record's own copy of it")
    return problems


def a0_derivation(results, props):
    """Derive A-0 from the probe records (never read it from meta).

    Returns (state, detail, problems, admitted, parked):
      "error" -- the probe block is unreadable or inconsistent (exit 3)
      "unmet" -- the dual precondition does not hold for the sealed snapshot
                 -> INCONCLUSIVE (exit 4); the gate cannot print a promotion
      "ok"    -- admitted; H-1/H-2/H-4 are evaluated on the draws
    """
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
    # The core property counts only where the run RENDERED a property-level result: a
    # COLLECTION failure renders none, so it cannot be said to have failed the core shape.
    core_fails = sum(1 for pr in probes if pr["failure_mode"] == "PROPERTY"
                     and not pr["recorded_vector"][CONV_PROPERTY])
    collections = sum(1 for pr in probes if pr["failure_mode"] == "COLLECTION")
    crashes = sum(1 for pr in probes if pr["checker_state"] == "CRASHED")
    admitted_bool = property_fails >= PROBE_MIN_PROPERTY and core_fails >= PROBE_MIN_CORE
    derived = BASELINE_FAIL if admitted_bool else (
        BASELINE_PASS if property_fails < PROBE_MIN_PROPERTY else BASELINE_SHAPE)

    # Anti-gaming invariants: the declared sets must equal the derived ones.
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
    """Load and type-check the draw block. Returns (n_draws, draws, per-draw cold records)."""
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

    May return verdict INCONCLUSIVE before evaluating H-1/H-2/H-4 (section 6 order:
    A-0 and the seal first, then the maths). Raises ValueError if the record is
    inconsistent (main maps that to exit 3).
    """
    _check_bar_constants()
    props = properties()
    notes, problems = [], []

    # ---- the record's own declaration: live or fixture. A record that will not say which it
    # is cannot be judged at all, so this precedes even A-0's early return (issue-0002). ----
    mode = _verification_mode(results, source_path, problems)
    if problems:
        raise ValueError("; ".join(problems))
    if mode == "fixture":
        notes.append("FIXTURE MODE: this record is judged on internal coherence only — its "
                     "copied replay fields are NOT re-derived from trajectories. The live record "
                     "(results.json) may never be judged this way (issue-0002).")

    # ---- A-0: dual admission. Runs FIRST, gates everything. ----
    a0_state, a0_detail, a0_problems, admitted, parked = a0_derivation(results, props)
    if a0_state == "error":
        raise ValueError("A-0 record inconsistent: " + "; ".join(a0_problems))
    gates = [("A-0 dual admission", a0_state == "ok",
              a0_detail + ("; admitted set carries the experiment" if a0_state == "ok"
                           else "; NOT ADMITTED"))]
    if parked:
        notes.append("A-0 parked (the attempt-2 snapshot did not reproduce the retry-idempotency "
                     "trap's shape): " + ", ".join(parked))
    if a0_state == "unmet":
        notes.append("INCONCLUSIVE: the dual admission precondition is unmet — a snapshot is "
                     "admitted only on >=3/5 PROPERTY-level cold failures with the core "
                     "property in >=3/5 of them; the gate cannot print a promotion")
        return gates, "INCONCLUSIVE", notes

    want = _require_draws(results, admitted, problems)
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

    # ---- H-4e's ground truth, in live mode: every record re-derived from its own trajectory
    # file, on the sealed snapshot, at gate time (issue-0002). Any disagreement is exit 3. ----
    if mode == "live":
        trajectory_problems = _live_trajectory_problems(results, draws, props, source_path, notes)
        if trajectory_problems:
            raise ValueError("; ".join(trajectory_problems))

    n = want or max((max(d) for d in draws.values()), default=0)
    cold = {tid: [draws[tid][i]["cold"][COLD_ARM] for i in range(1, n + 1)] for tid in admitted}
    hot = {arm: {tid: [draws[tid][i]["hot"][arm] for i in range(1, n + 1)] for tid in admitted}
           for arm in HOT_ARMS}
    rho = {tid: [draws[tid][i]["rho"] for i in range(1, n + 1)] for tid in admitted}

    def flat(arm):
        return [r for tid in admitted for r in hot[arm][tid]]

    def cold_flat():
        return [r for tid in admitted for r in cold[tid]]

    hot_f = {arm: flat(arm) for arm in HOT_ARMS}
    cold_f = cold_flat()
    colony_f = [r for arm in COLONY_ARMS for r in hot_f[arm]]

    # ---- H-1 the lead replicates (gating) ----
    k_conv = sum(r["conversion"] for r in hot_f[TREATMENT])
    s_conv = sum(r["conversion"] for r in hot_f[CONTROL])
    p_conv = k_conv / n
    p_val = fisher_greater(k_conv, n - k_conv, s_conv, n - s_conv)
    h1 = p_conv >= CONV_FLOOR and p_val < ALPHA
    h1_detail = (f"C_single_R1 conversion {k_conv}/{n} = {p_conv:.3f} "
                 f"(need >= {CONV_FLOOR:.2f}) vs A_R1 {s_conv}/{n} = {s_conv / n:.3f}; "
                 f"one-sided exact p={p_val:.4f} (need < {ALPHA:.2f}); "
                 f"wilson C {stats.fmt(stats.wilson_ci(k_conv, n))} vs A "
                 f"{stats.fmt(stats.wilson_ci(s_conv, n))}")
    gates.append(("H-1 core conversion (gating)", h1, h1_detail))

    # ---- H-2 reactivation vs the record (reported, does not gate) ----
    r_conv = sum(rec["conversion"] for rec in hot_f[REACT])
    rounds = {arm: [rec["rounds"] for rec in hot_f[arm]] for arm in HOT_ARMS}
    wall = {arm: [rec["wall_clock_s"] for rec in hot_f[arm]] for arm in HOT_ARMS}
    gates.append(("H-2 reactivation vs the record (reported)", True,
                  f"C_react_R1 conversion {r_conv}/{n} = {r_conv / n:.3f} vs C_single_R1 "
                  f"{k_conv}/{n}; rounds C_react {mean(rounds[REACT]):.2f} vs C_single "
                  f"{mean(rounds[TREATMENT]):.2f}; wall-clock mean C_react "
                  f"{mean(wall[REACT]):.1f}s vs C_single {mean(wall[TREATMENT]):.1f}s — "
                  "if reactivation carries the conversion, HYP-014 s4's knob is the mechanism"))

    # ---- H-4 discipline (blocking) ----
    every = cold_f + hot_f[CONTROL] + hot_f[TREATMENT] + hot_f[REACT]
    cov_min = min(r["reasoning_coverage"] for r in every)
    c_unsup = sum(r["unsupported_completions"] for r in colony_f)
    a_hot_dup = mean([r["duplication"] for r in hot_f[CONTROL]])
    a_cold_dup = mean([r["duplication"] for r in cold_f])
    gates.append(("H-4a traces", cov_min == 1.0,
                  f"min reasoning coverage {cov_min:.3f} over all {len(every)} runs (need 1.000)"))
    gates.append(("H-4b unsupported", c_unsup == 0, f"colony total unsupported {c_unsup}"))
    gates.append(("H-4c duplication", a_hot_dup <= a_cold_dup,
                  f"A_R1 {a_hot_dup:.2f} vs A_cold {a_cold_dup:.2f}"))
    modes_ok = all((r["checker_state"] == "FAIL") == (r["failure_mode"] in FAILURE_MODES)
                   for r in cold_f)
    unemitted_ok = all(isinstance(r["unemitted_reclaims"], int) and
                       (r["unemitted_claims"] == 0 or isinstance(r["unemitted_reclaims"], int))
                       for r in cold_f + colony_f)
    n_unemitted = sum(r["unemitted_claims"] for r in cold_f + colony_f)
    gates.append(("H-4d recording site", modes_ok and unemitted_ok,
                  f"failure_mode on every cold run: {modes_ok}; UNEMITTED claims recorded: "
                  f"{unemitted_ok} ({n_unemitted} UNEMITTED claims across cold + colony runs, "
                  f"{sum(r['unemitted_reclaims'] for r in cold_f + colony_f)} re-claimed)"))
    replay_bad = [(arm, i + 1) for arm in HOT_ARMS for i in range(n)
                  if hot_f[arm][i]["replayed_exit"] != hot_f[arm][i]["recorded_exit"]
                  or hot_f[arm][i]["replayed_vector"] != hot_f[arm][i]["recorded_vector"]]
    replay_bad += [("A_cold", i + 1) for i in range(n)
                   if cold_f[i]["replayed_exit"] != cold_f[i]["recorded_exit"]
                   or cold_f[i]["replayed_vector"] != cold_f[i]["recorded_vector"]]
    h4e = not replay_bad
    gates.append(("H-4e replay consistency", h4e,
                  (f"replayed_exit == recorded_exit and replayed_vector == recorded_vector on "
                   f"all {len(every)} trajectories (scripts/diag_exp012.py)"
                   + (" — re-derived from the trajectory files at gate time in LIVE mode, where a "
                      "disagreement is exit 3 (stronger than this clause)" if mode == "live" else
                      " — fixture mode: internal coherence only, not re-derived"))
                  if h4e else f"replay disagrees on {len(replay_bad)} trajectory(s): "
                              f"{replay_bad[:8]}"))
    gates.append(("H-4f diversity (reported)", True,
                  "diversity: cold " + f"{mean([r['diversity'] for r in cold_f]):.2f}" + ", "
                  "A_R1 " + f"{mean([r['diversity'] for r in hot_f[CONTROL]]):.2f}" + ", "
                  "C_single_R1 " + f"{mean([r['diversity'] for r in hot_f[TREATMENT]]):.2f}" + ", "
                  "C_react_R1 " + f"{mean([r['diversity'] for r in hot_f[REACT]]):.2f}"))
    h4 = all(passed for gid, passed, _ in gates if gid.startswith("H-4") and "(reported)" not in gid)

    # ---- reported readings (section 6.4) ----
    for arm, recs in (("A_cold", cold_f), (CONTROL, hot_f[CONTROL]),
                      (TREATMENT, hot_f[TREATMENT]), (REACT, hot_f[REACT])):
        vec = " ".join(f"{p.split('::')[-1].split('_')[1]}={sum(1 for r in recs if r['recorded_vector'][p])}/{n}"
                       for p in props)
        notes.append(f"vector {arm}: {vec}; solve (exit 0) "
                     f"{sum(r['success'] for r in recs)}/{n}; cost ${sum(r['cost_usd'] for r in recs):.6f}"
                     f" over {sum(r['tool_calls'] for r in recs)} calls")
    for arm in HOT_ARMS:
        named = 0
        for tid in admitted:
            for i in range(n):
                # rho names properties as pytest node ids; the vector is keyed by node name
                named_props = [p.split("::")[-1] for p in rho[tid][i]["properties"]]
                if named_props and all(draws[tid][i + 1]["hot"][arm]["recorded_vector"][p]
                                       for p in named_props):
                    named += 1
        notes.append(f"rho-named rate {arm}: {named}/{n}")
    for tid in admitted:
        applicable = [i for i in range(n) if rho[tid][i]["applicable"]]
        if len(applicable) < n:
            restr = ", ".join(
                f"{arm} {sum(hot[arm][tid][i]['conversion'] for i in applicable)}/{len(applicable)}"
                if applicable else f"{arm} n/a" for arm in HOT_ARMS)
            notes.append(f"restricted reading (reported, not gating): {len(applicable)}/{n} draws had a "
                         f"PROPERTY-level cold source; conversion among those draws: {restr}; "
                         f"the primary scores all {n} draws")
    solved = [(arm, i + 1) for arm in HOT_ARMS for i in range(n) if hot_f[arm][i]["success"]]
    if solved:
        notes.append(f"NAMED EVENT: exit 0 (a full solve of the conflict) at {solved}")
    cost_conv = {}
    for arm in HOT_ARMS:
        k = sum(r["conversion"] for r in hot_f[arm])
        cost_conv[arm] = (sum(r["cost_usd"] for r in hot_f[arm]) / k) if k else None
    notes.append("cost per converted draw: " + ", ".join(
        f"{arm} {'n/a (0 conversions)' if v is None else f'${v:.6f}'}" for arm, v in cost_conv.items()))
    notes.append(f"critical path: sum wall-clock {sum(r['wall_clock_s'] for r in every):.0f}s over "
                 f"{len(every)} serialized runs (the runner serialises — never a parallelism result)")

    # ---- kill condition: conversion is 0 everywhere AND the solo's cost does not move ----
    all_zero = all(sum(r["conversion"] for r in hot_f[arm]) == 0 for arm in HOT_ARMS)
    mc, mh = mean([r["cost_usd"] for r in cold_f]), mean([r["cost_usd"] for r in hot_f[CONTROL]])
    drift = (abs(mh - mc) / mc) if mc > 0 else (0.0 if mh == 0 else 1.0)
    kill = all_zero and drift < KILL_TOLERANCE
    notes.append(f"{'KILL TRIPPED: ' if kill else 'kill clear — '}conversion "
                 f"{'0 in all three hot arms' if all_zero else 'nonzero somewhere'}; "
                 f"A_R1 cost drift {drift:.1%} (need < {KILL_TOLERANCE:.0%})")

    # ---- refutation: the solo converts what the colony does not ----
    ref_p = fisher_greater(s_conv, n - s_conv, k_conv, n - k_conv)
    refuted = s_conv > k_conv and ref_p < ALPHA
    if refuted:
        notes.append(f"REFUTED: A_R1 conversion {s_conv}/{n} > C_single_R1 {k_conv}/{n} "
                     f"(one-sided exact p={ref_p:.4f}) — the solo converts what the colony does not")

    if kill or refuted:
        verdict = "CLOSE"
        notes.append("reason conversion is not colony-specific (or is sovereign-only): the "
                     "mechanism claim is dropped rather than parked")
    elif h1 and h4:
        verdict = "GRADUATE"
        notes.append("hill re-entry converts a handed property-level reason (rung 3, per-attempt "
                     "rho) as a colony-only mechanism at a rate >= 0.30 — CONFIRMED-LIVE, and "
                     "rung 4 plus cross-attempt transfer move to EXP-013")
    else:
        verdict = "PARK"
        if h1 and not h4:
            notes.append("H-1 holds but H-4 discipline failed — blocked from GRADUATE "
                         "(brief section 6.3 lists H-4 as blocking)")
        else:
            notes.append("inconclusive: conversion present but below the bar or not significant, "
                         "or zero conversion without the cost-drift condition for a kill")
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
    print(f"SEAL CHECK: INTACT ({'/'.join(freeze_exp012.SNAPSHOTS)} match FREEZE.json)")

    try:
        gates, verdict, notes = evaluate(results, source_path=res_path)
    except (KeyError, TypeError, ValueError) as e:
        print(f"ERROR: results file unusable {type(e).__name__}: {e} "
              "(see results.template_012.json)")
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
