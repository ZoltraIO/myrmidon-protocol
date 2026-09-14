"""EXP-014 gate fixture verifier — pins every verdict branch BEFORE any live run.

Zero live calls, no lane key, no network. Imports the pre-registered gate, evaluates each fixture
with the gate's own `evaluate()`, and runs the same fixture through `main()` so the exit code (the
thing the lab reads) is pinned too — `main()` also verifies the seal, which exists from the freeze
tick onward.

A gate whose branches were pinned before the live run cannot be argued into a different verdict
afterwards (LAB_RULES section 9). Beyond the verdict/exit pins this suite enforces three structural
properties the registration makes load-bearing:

  * **a PASSING fixture for every blocking clause.** Every GRADUATE fixture must fail NO blocking
    H-4-prime clause — that is the satisfiability proof HYP-020 section 4 Law 1 demands, and it is
    asserted here rather than asserted in prose.
  * **the three gating stages are really ordered.** The E1-unmet fixture must stop after A-0 and E1
    (the colony arms are never read, so no E2/E3/H-4 line may exist), and the E1-CLEARS-COLONY-UNRUN
    fixture must refuse a verdict rather than judge a record whose colony phase has not run.
  * **H-4-e-prime can still FIRE.** Law 2's relaxation must not turn the clause off: the
    reading-set membership fixture PASSES while a replay outside the recorded set FAILS.

Usage: python3 scripts/check_gate_014_fixtures.py
Exit 0 = all fixtures match, 1 = a mismatch.
"""

import contextlib
import importlib.util
import io
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
EXP = LAB / "experiments" / "EXP-014"
FIXTURES = EXP / "fixtures"

EXPECTED = {
    # section 6.3 — the registered content clearing / near-miss cases
    "results_fixture_graduate_union_5_of_15_vs_0.json": "GRADUATE",
    "results_fixture_graduate_union_6_of_15_vs_1.json": "GRADUATE",
    "results_fixture_graduate_union_8_of_15_vs_2.json": "GRADUATE",
    "results_fixture_park_floor_union_4_of_15_vs_0.json": "PARK",
    "results_fixture_park_near_miss_union_7_of_15_vs_2.json": "PARK",
    "results_fixture_park_union_both_arms_below_bar.json": "PARK",
    # section 6.3 — the E4 attribution pair
    "results_fixture_park_e4_field_matches_treatment.json": "PARK",
    "results_fixture_graduate_e4_smallest_margin.json": "GRADUATE",
    # the kill and the refutation route
    "results_fixture_close_kill_zero_union_both_arms.json": "CLOSE",
    "results_fixture_close_refutation.json": "CLOSE",
    # the E2 power floor and the delivery bar
    "results_fixture_inconclusive_union_never_evaluable.json": "INCONCLUSIVE",
    "results_fixture_inconclusive_denominator_below_floor.json": "INCONCLUSIVE",
    "results_fixture_inconclusive_e2_below_bar.json": "INCONCLUSIVE",
    # A-0 unmet: a diagnostic, never a promotion
    "results_fixture_inconclusive_a0_shape.json": "INCONCLUSIVE",
    "results_fixture_inconclusive_a0_collection.json": "INCONCLUSIVE",
    "results_fixture_inconclusive_a0_pass.json": "INCONCLUSIVE",
    # STAGE 1 — E1 has its own exit code, and the colony arms are not read
    "results_fixture_instrument_e1_11_of_15_calibration_only.json": "INSTRUMENT",
    # STAGE 1 at exactly the bar, with the colony read present
    "results_fixture_graduate_e1_exactly_12_of_15.json": "GRADUATE",
    # Law 2 in both directions
    "results_fixture_graduate_h4e_reading_set_membership.json": "GRADUATE",
    "results_fixture_park_h4e_reading_outside_set.json": "PARK",
    "results_fixture_park_h4e_replay_exit_drift.json": "PARK",
    # H-4-prime is BLOCKING: the content bars hold and the discipline clause does not -> PARK
    "results_fixture_park_h4a_coverage.json": "PARK",
    "results_fixture_park_h4b_unsupported.json": "PARK",
    "results_fixture_park_h4c_dup_round_out_of_geometry.json": "PARK",
    "results_fixture_park_h4d_mode_missing.json": "PARK",
    "results_fixture_park_h4f_worker_ceiling_drift.json": "PARK",
    "results_fixture_park_h4f_recorder_ceiling_drift.json": "PARK",
    "results_fixture_park_h4g_r4_extra_line.json": "PARK",
    "results_fixture_park_h4g_coupling_content_drift.json": "PARK",
    "results_fixture_park_h4h_recorder_not_invoked.json": "PARK",
    "results_fixture_park_h4h_visibility_wide.json": "PARK",
    "results_fixture_park_h4h_retry_after_parse.json": "PARK",
}
# The fixtures whose verdict is INSTRUMENT must never carry a colony reading.
INSTRUMENT_ONLY = {
    "results_fixture_instrument_e1_11_of_15_calibration_only.json": ("A-0", "E1"),
}
# Each of these must raise ValueError from evaluate() (schema error) and exit 3 from main().
ERRORS = {
    "results_fixture_error_declared_set.json": "declared admitted set disagrees with the probes",
    "results_fixture_error_mode_on_pass.json": "a failure_mode on a PASS run",
    "results_fixture_error_conversion_disagrees.json": "conversion disagrees with the vector",
    "results_fixture_error_incomplete_draws.json": "a draw is missing",
    "results_fixture_error_rho_authored.json": "rho names a property its cold source passed",
    "results_fixture_error_r4_hash_drift.json": "the R4 handed hash does not match the R4 block",
    "results_fixture_error_geometry_drift.json": "the harness geometry drifted (5 workers)",
    "results_fixture_error_worker_ceiling_drift.json":
        "the WORKERS' ceiling drifted (HELD at 4000 by I-1)",
    "results_fixture_error_sentinel_leak.json": "the redaction sentinel leaked into a block",
    "results_fixture_error_completion_tokens_missing.json": "no per-call completion tokens",
    "results_fixture_error_unemitted_count_mismatch.json": "an UNEMITTED count with no evidence",
    "results_fixture_error_dup_round_length.json":
        "duplication_per_round does not match the round count",
    "results_fixture_error_dup_mean_disagrees.json":
        "duplication is not the mean of its own per-round readings",
    "results_fixture_error_modal_not_in_reading_set.json":
        "the modal reading is not in its own recorded reading set",
    "results_fixture_error_reading_set_samples.json": "the offline sampling k drifted from 3",
    "results_fixture_error_null_dose_block_differs.json":
        "a null_dose draw was handed a block other than the rung-3 block (the ITT fallback)",
    "results_fixture_error_recorder_attempts_over_retry.json":
        "more recorder attempts than the declared one retry",
    "results_fixture_error_probe_disagrees.json":
        "the A-0 probe block disagrees with the draw's own cold record",
    "results_fixture_admission_e1_clears_colony_unrun.json":
        "E1 CLEARS but the colony read has not run — an admission check, not a verdict",
}


def load_gate():
    spec = importlib.util.spec_from_file_location("benchmark_gate_014",
                                                 EXP / "benchmark_gate_014.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# The H-4 fixtures must fail EXACTLY the clause they are named for, and the A-0 fixtures exactly
# A-0: a fixture that fails two clauses pins neither, and would let a later edit move one of them
# without the suite noticing.
ONLY_FAIL = {
    "results_fixture_park_h4a_coverage.json": ("H-4a",),
    "results_fixture_park_h4b_unsupported.json": ("H-4b",),
    "results_fixture_park_h4c_dup_round_out_of_geometry.json": ("H-4c'",),
    "results_fixture_park_h4d_mode_missing.json": ("H-4d",),
    "results_fixture_park_h4e_reading_outside_set.json": ("H-4e'",),
    "results_fixture_park_h4e_replay_exit_drift.json": ("H-4e'",),
    "results_fixture_park_h4f_worker_ceiling_drift.json": ("H-4f",),
    "results_fixture_park_h4f_recorder_ceiling_drift.json": ("H-4f",),
    "results_fixture_park_h4g_r4_extra_line.json": ("H-4g",),
    "results_fixture_park_h4g_coupling_content_drift.json": ("H-4g",),
    "results_fixture_park_h4h_recorder_not_invoked.json": ("H-4h",),
    "results_fixture_park_h4h_visibility_wide.json": ("H-4h",),
    "results_fixture_park_h4h_retry_after_parse.json": ("H-4h",),
    "results_fixture_inconclusive_a0_shape.json": ("A-0",),
    "results_fixture_inconclusive_a0_collection.json": ("A-0",),
    "results_fixture_inconclusive_a0_pass.json": ("A-0",),
    "results_fixture_park_e4_field_matches_treatment.json": ("E4",),
}


def run_main(gate, path):
    """main() with the fixture path, stdout captured. Returns (exit_code, output)."""
    buf = io.StringIO()
    old = sys.argv
    sys.argv = ["benchmark_gate_014.py", str(path)]
    try:
        with contextlib.redirect_stdout(buf):
            rc = gate.main()
    finally:
        sys.argv = old
    return rc, buf.getvalue()


def union_counts(gate, results, props):
    """The gate's own union arithmetic, recomputed here for the printout."""
    admitted = results["meta"].get("admitted_tasks") or []
    per = {arm: 0 for arm in gate.HOT_ARMS}
    if not admitted:
        return 0, 0, per
    tid = admitted[0]
    draws = results["tasks"][tid]["draws"]
    ev = sat = 0
    per = {arm: 0 for arm in gate.HOT_ARMS}
    for i in sorted(draws, key=int):
        d = draws[i]
        if "hot" not in d:
            continue
        ep = gate.union_endpoint(d, props)
        if ep["evaluable"]:
            ev += 1
            if ep["has_target"]:
                sat += 1
            for arm in gate.HOT_ARMS:
                per[arm] += int(ep["satisfied"][arm])
    return ev, sat, per


def h4_failing(gates):
    return tuple(gid.split()[0] for gid, passed, _ in gates
                 if not passed and gid.startswith("H-4") and "(reported)" not in gid)


def main():
    gate = load_gate()
    props = list(gate.properties())
    bad = 0
    print(f"gate properties ({len(props)}): {props}")
    print(f"core={gate.CORE_PROPERTY}")
    print(f"mirror={gate.MIRROR_PROPERTY}")
    print(f"bars: UNION_FLOOR={gate.UNION_FLOOR} ALPHA={gate.ALPHA} MIN_CLEAN={gate.MIN_CLEAN} "
          f"DELIVERED_FLOOR={gate.DELIVERED_FLOOR} MIN_DENOM={gate.MIN_DENOM} N_CAL={gate.N_CAL}")
    print(f"ceilings: workers={gate.WORKER_CEILING} recorder={gate.RECORDER_CEILING}; "
          f"reading-set k={gate.READING_SET_K}; H-4c' bound={gate.DUPLICATION_ROUND_MAX}")
    print(f"probe -> {gate.PROBE_MIN_PROPERTY}/5 PROPERTY + core in {gate.PROBE_MIN_CORE}/5")
    print(f"arms: cold={gate.COLD_ARM} hot={gate.HOT_ARMS} treatment={gate.TREATMENT} "
          f"control={gate.CONTROL} field={gate.FIELD}")
    print(f"geometry: {gate.GEOMETRY}")
    print(f"N: primary={gate.N_PRIMARY} cohort2={gate.N_COHORT2} baselines={gate.BASELINE_VALUES} "
          f"modes={gate.FAILURE_MODES} failure classes={gate.FAILURE_CLASSES}")
    print(f"exit map: {gate.VERDICT_EXIT}")
    print(f"replay instrument present: {gate.diag_exp014 is not None}\n")

    for name, expected in EXPECTED.items():
        results = json.loads((FIXTURES / name).read_text())
        try:
            gates, verdict, notes = gate.evaluate(results)
        except Exception as e:  # noqa: BLE001 - a fixture that crashes the gate is a failure
            print(f"[FAIL] {name}: gate raised {type(e).__name__}: {e}")
            bad += 1
            continue
        rc, out = run_main(gate, FIXTURES / name)
        want_rc = gate.VERDICT_EXIT[expected]
        ok = verdict == expected and rc == want_rc
        bad += 0 if ok else 1
        ev, sat, per = union_counts(gate, results, props)
        print(f"[{'ok' if ok else 'FAIL'}] {name}: verdict={verdict} exit={rc} "
              f"(expected {expected}/{want_rc})")
        print(f"         union: evaluable {ev}/15, CORE in the union on {sat}; satisfied "
              + ", ".join(f"{a} {v}" for a, v in per.items()))
        failing = tuple(gid.split()[0] for gid, passed, _ in gates if not passed)
        if name in ONLY_FAIL:
            clauses_ok = failing == ONLY_FAIL[name]
            bad += 0 if clauses_ok else 1
            print(f"         failing clauses: {failing} (expected exactly {ONLY_FAIL[name]}) "
                  f"{'ok' if clauses_ok else 'MISMATCH'}")
        if expected == "GRADUATE":
            # HYP-020 section 4 Law 1: every blocking clause must have a PASSING fixture, and the
            # GRADUATE fixtures are it. A GRADUATE fixture failing any blocking H-4 clause would
            # mean a clause with no satisfiable case.
            h4bad = h4_failing(gates)
            bad += 0 if not h4bad else 1
            print(f"         blocking H-4 clauses all PASS on this fixture: "
                  f"{'yes' if not h4bad else f'NO — {h4bad}'}")
        if name in INSTRUMENT_ONLY:
            seen = tuple(gid.split()[0] for gid, _, _ in gates)
            ok2 = seen == INSTRUMENT_ONLY[name]
            bad += 0 if ok2 else 1
            print(f"         gating stages read: {seen} (expected exactly "
                  f"{INSTRUMENT_ONLY[name]} — the colony arms are NOT read) {'ok' if ok2 else 'MISMATCH'}")
        for gid, passed, detail in gates:
            print(f"         {'PASS' if passed else 'FAIL'} {gid}: {detail[:200]}")
        for n_ in notes[:4]:
            print(f"         (i) {n_[:200]}")

    for name, why in ERRORS.items():
        results = json.loads((FIXTURES / name).read_text())
        raised = None
        try:
            gate.evaluate(results)
        except ValueError as e:
            raised = e
        except Exception as e:  # noqa: BLE001 - the wrong exception is a failure
            print(f"[FAIL] {name}: raised {type(e).__name__}, wanted ValueError ({e})")
            bad += 1
            continue
        rc, out = run_main(gate, FIXTURES / name)
        ok = raised is not None and rc == 3
        bad += 0 if ok else 1
        detail = str(raised)[:110] if raised else "gate returned a verdict on an invalid record"
        print(f"[{'ok' if ok else 'FAIL'}] {name}: exit={rc} (expected 3; {why}) — {detail}")

    # Law 2 must be a RELAXATION, not an OFF SWITCH: the same record with the replay reading
    # forced outside the recorded set must flip the clause to FAIL. Nothing on disk is touched.
    base_name = "results_fixture_graduate_h4e_reading_set_membership.json"
    alt = json.loads((FIXTURES / base_name).read_text())
    d = alt["tasks"]["J-01"]["draws"]["2"]["hot"]["R4"]
    d["recorded_reading_sets"][props[1]] = [True]
    d["replayed_vector"][props[1]] = False
    try:
        _g, _v, _n = gate.evaluate(alt)
        law2 = h4_failing(_g) == ("H-4e'",)
    except Exception as e:  # noqa: BLE001
        law2 = False
        print(f"         (flip probe raised {type(e).__name__}: {e})")
    bad += 0 if law2 else 1
    print(f"[{'ok' if law2 else 'FAIL'}] Law 2 flips: the same replay outside the recorded set "
          f"fails H-4e' exactly {'ok' if law2 else 'MISMATCH'}")

    # The seal wrapper is exercised on the real frozen tree, not on a fixture.
    rc, out = run_main(gate, EXP / "results.template_014.json")
    unpinned_ok = rc == 3
    bad += 0 if unpinned_ok else 1
    print(f"[{'ok' if unpinned_ok else 'FAIL'}] results.template_014.json (nulls): exit={rc} "
          f"(expected 3 — a template must never yield a verdict)")
    print(f"  seal line from that run: {[l for l in out.splitlines() if l.startswith('SEAL CHECK')]}")

    # The gate's own TAMPERED branch: a valid fixture against a one-bit-flipped /tmp copy of the
    # frozen tree must exit 3 and print no verdict. Nothing on disk in the lab is touched.
    import shutil
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        tmp_tasks = Path(td) / "tasks"
        shutil.copytree(gate.TASKS, tmp_tasks)
        victim = tmp_tasks / gate.freeze_exp014.SNAPSHOTS[0] / "app" / "spool.py"
        blob = bytearray(victim.read_bytes())
        blob[0] ^= 0x01
        victim.write_bytes(bytes(blob))
        real_tasks, gate.TASKS = gate.TASKS, tmp_tasks
        try:
            rc, out = run_main(gate, FIXTURES / "results_fixture_graduate_union_5_of_15_vs_0.json")
        finally:
            gate.TASKS = real_tasks
    tamper_ok = rc == 3 and "TAMPERED" in out and "VERDICT" not in out
    bad += 0 if tamper_ok else 1
    print(f"[{'ok' if tamper_ok else 'FAIL'}] tampered seal (one flipped bit, /tmp copy): exit={rc} "
          f"(expected 3, TAMPERED, no verdict)")

    # A LIVE record without the replay instrument must refuse to be judged (brief section 10.4):
    # the gate never invents the ground truth it cannot derive. Proven by hiding the module.
    live = json.loads((FIXTURES / "results_fixture_graduate_union_5_of_15_vs_0.json").read_text())
    live.pop("_fixture", None)
    live["meta"]["verification_mode"] = "live"
    real_diag, gate.diag_exp014 = gate.diag_exp014, None
    try:
        raised = None
        try:
            gate.evaluate(live, source_path=EXP / "results.json")
        except gate.Refusal as e:
            raised = e
        except ValueError as e:
            raised = e
    finally:
        gate.diag_exp014 = real_diag
    missing_ok = raised is not None and "diag_exp014" in str(raised)
    bad += 0 if missing_ok else 1
    print(f"[{'ok' if missing_ok else 'FAIL'}] live record without the replay instrument: "
          f"{'refused' if missing_ok else 'NOT refused'} — "
          f"{str(raised)[:110] if raised else 'the gate judged it anyway'}")

    # A LIVE replay refusal must PRINT the H-4 block before it refuses (brief section 6.5): the
    # exception carries the gate block, and main() prints it before the refusal lines. Proven with
    # a stubbed replay instrument and a /tmp trajectory store, so nothing on disk in the lab is read
    # or touched.
    class _StubDiag:
        @staticmethod
        def replay(traj, task_src):
            return {"replayed_exit": 1, "vector": {p: False for p in props},
                    "replayed_token": "J01A3-FAIL", "failure_mode": "PROPERTY",
                    "recorded_exit": 1, "recorded_token": "J01A3-FAIL",
                    "replay_agrees": True, "token_agrees": True}

    import hashlib as _hl
    with tempfile.TemporaryDirectory() as td2:
        root = Path(td2)
        (root / "trajectories").mkdir()
        trajfile = root / "trajectories" / "stub.json"
        trajfile.write_text(json.dumps({"stub": True}))
        digest = _hl.sha256(trajfile.read_bytes()).hexdigest()
        live2 = json.loads((FIXTURES / "results_fixture_graduate_union_5_of_15_vs_0.json").read_text())
        live2.pop("_fixture", None)
        live2["meta"]["verification_mode"] = "live"
        for i in sorted(live2["tasks"]["J-01"]["draws"], key=int):
            draw_i = live2["tasks"]["J-01"]["draws"][i]
            for arm in (gate.COLD_ARM,) + gate.HOT_ARMS:
                rec = (draw_i["cold"][gate.COLD_ARM] if arm == gate.COLD_ARM
                       else draw_i["hot"][arm])
                rec["traj"] = {"file": "stub.json", "sha256": digest}
        probe_path = root / "live_probe.json"
        probe_path.write_text(json.dumps(live2))
        real_exp, gate.EXP = gate.EXP, root
        real_diag, gate.diag_exp014 = gate.diag_exp014, _StubDiag
        try:
            rc, out = run_main(gate, probe_path)
        finally:
            gate.EXP = real_exp
            gate.diag_exp014 = real_diag
    refusal_ok = (rc == 3 and "REPLAY REFUSAL" in out and "H-4" in out
                  and out.index("H-4") < out.index("REPLAY REFUSAL") and "VERDICT:" not in out)
    bad += 0 if refusal_ok else 1
    print(f"[{'ok' if refusal_ok else 'FAIL'}] a replay refusal PRINTS the H-4 block BEFORE the "
          f"refusal: exit={rc}, H-4-before-refusal={'yes' if refusal_ok else 'NO'}, "
          f"no verdict={'yes' if 'VERDICT:' not in out else 'NO'}")

    print(f"\n{'ALL FIXTURES MATCH' if bad == 0 else f'{bad} FIXTURE(S) MISMATCHED'}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
