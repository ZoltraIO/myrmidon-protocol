"""EXP-013 gate fixture verifier — pins every verdict branch BEFORE any live run.

Zero live calls, no lane key, no network. Imports the pre-registered gate, evaluates each
fixture with the gate's own `evaluate()`, and runs the same fixture through `main()` so the
exit code (the thing the lab reads) is pinned too — `main()` also verifies the seal, which
exists from the freeze tick onward.

A gate whose branches were pinned before the live run cannot be argued into a different verdict
afterwards (LAB_RULES section 9). This verifier also prints the union arithmetic each fixture was
built to land on, so the fixture and the pre-registered power bar can be read against each other.

Usage: python3 scripts/check_gate_013_fixtures.py
Exit 0 = all fixtures match, 1 = a mismatch.
"""

import contextlib
import importlib.util
import io
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
EXP = LAB / "experiments" / "EXP-013"
FIXTURES = EXP / "fixtures"

EXPECTED = {
    # the registered boundary cases (brief section 6.3 / design/power_bars_013.txt)
    "results_fixture_graduate_union_5_of_15_vs_0.json": "GRADUATE",
    "results_fixture_graduate_union_6_of_15_vs_1.json": "GRADUATE",
    "results_fixture_graduate_union_8_of_15_vs_2.json": "GRADUATE",
    "results_fixture_park_floor_union_4_of_15_vs_0.json": "PARK",
    "results_fixture_park_near_miss_union_7_of_15_vs_2.json": "PARK",
    "results_fixture_park_union_both_arms_below_bar.json": "PARK",
    "results_fixture_park_union_never_evaluable.json": "PARK",
    "results_fixture_park_non_comparable_baseline.json": "PARK",
    # the kill and the refutation route
    "results_fixture_close_kill_zero_union_both_arms.json": "CLOSE",
    "results_fixture_close_refutation.json": "CLOSE",
    # A-0 unmet: a diagnostic, never a promotion
    "results_fixture_inconclusive_a0_shape.json": "INCONCLUSIVE",
    "results_fixture_inconclusive_a0_collection.json": "INCONCLUSIVE",
    "results_fixture_inconclusive_a0_pass.json": "INCONCLUSIVE",
    # H-4 is blocking: the union bar holds and the discipline clause does not
    "results_fixture_park_discipline_replay.json": "PARK",
    "results_fixture_park_h4d_mode_missing.json": "PARK",
    "results_fixture_park_h4f_ceiling_drift.json": "PARK",
    "results_fixture_park_h4g_r4_extra_line.json": "PARK",
    "results_fixture_park_h4h_recorder_not_invoked.json": "PARK",
    "results_fixture_park_h4h_visibility_wide.json": "PARK",
}
# Each of these must raise ValueError from evaluate() (schema error) and exit 3 from main().
ERRORS = {
    "results_fixture_error_declared_set.json": "declared admitted set",
    "results_fixture_error_mode_on_pass.json": "a failure_mode on a PASS run",
    "results_fixture_error_conversion_disagrees.json": "conversion disagrees with the vector",
    "results_fixture_error_incomplete_draws.json": "a draw is missing",
    "results_fixture_error_rho_authored.json": "rho names a property its cold source passed",
    "results_fixture_error_r4_hash_drift.json": "the R4 handed hash does not match the R4 block",
    "results_fixture_error_geometry_drift.json": "the harness geometry drifted (5 workers)",
    "results_fixture_error_sentinel_leak.json": "the redaction sentinel leaked into a block",
    "results_fixture_error_completion_tokens_missing.json": "no per-call completion tokens",
    "results_fixture_error_unemitted_count_mismatch.json": "an UNEMITTED count with no evidence",
    # amendment-004 (2026-09-13): the CRASHED state is UNREACHABLE in the frozen gate — every
    # CRASHED record is a schema error by one of two independent clauses, so a host-caused void on
    # any arm voids the whole corpus's verdict (exit 3) instead of contributing a union satisfaction.
    "results_fixture_error_crashed_void_control.json":
        "a CRASHED hot record with no verdict token (the LIVE void shape, R3 d6) — the gate refuses "
        "the corpus (a null checker_token) rather than reading the all-true void as a satisfaction",
    "results_fixture_error_crashed_token_contradiction.json":
        "a CRASHED state beside a verdict token — the other direction of the same unreachable state",
}


def load_gate():
    spec = importlib.util.spec_from_file_location("benchmark_gate_013",
                                                 EXP / "benchmark_gate_013.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# The H-4 fixtures must fail EXACTLY the clause they are named for, and the A-0 fixtures exactly
# A-0: a fixture that fails two clauses pins neither, and would let a later edit move one of them
# without the suite noticing.
ONLY_FAIL = {
    "results_fixture_park_discipline_replay.json": ("H-4e",),
    "results_fixture_park_h4d_mode_missing.json": ("H-4d",),
    "results_fixture_park_h4f_ceiling_drift.json": ("H-4f",),
    "results_fixture_park_h4g_r4_extra_line.json": ("H-4g",),
    "results_fixture_park_h4h_recorder_not_invoked.json": ("H-4h",),
    "results_fixture_park_h4h_visibility_wide.json": ("H-4h",),
    "results_fixture_inconclusive_a0_shape.json": ("A-0",),
    "results_fixture_inconclusive_a0_collection.json": ("A-0",),
    "results_fixture_inconclusive_a0_pass.json": ("A-0",),
}


def run_main(gate, path):
    """main() with the fixture path, stdout captured. Returns (exit_code, output)."""
    buf = io.StringIO()
    old = sys.argv
    sys.argv = ["benchmark_gate_013.py", str(path)]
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
        ep = gate.union_endpoint(draws[i], props)
        if ep["evaluable"]:
            ev += 1
            if ep["has_target"]:
                sat += 1
            for arm in gate.HOT_ARMS:
                per[arm] += int(ep["satisfied"][arm])
    return ev, sat, per


def main():
    gate = load_gate()
    props = list(gate.properties())
    bad = 0
    print(f"gate properties ({len(props)}): {props}")
    print(f"core={gate.CONV_PROPERTY} floor={gate.UNION_FLOOR} alpha={gate.ALPHA} "
          f"min_clean={gate.MIN_CLEAN}")
    print(f"probe -> {gate.PROBE_MIN_PROPERTY}/5 PROPERTY + core in {gate.PROBE_MIN_CORE}/5")
    print(f"arms: cold={gate.COLD_ARM} hot={gate.HOT_ARMS} treatment={gate.TREATMENT} "
          f"control={gate.CONTROL} field={gate.FIELD}")
    print(f"geometry: {gate.GEOMETRY}")
    print(f"N: primary={gate.N_PRIMARY} cohort2={gate.N_COHORT2} "
          f"baselines={gate.BASELINE_VALUES} modes={gate.FAILURE_MODES}")
    print(f"exit map: {gate.VERDICT_EXIT}")
    print(f"replay instrument present: {gate.diag_exp013 is not None}\n")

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
        print(f"         union: evaluable {ev}/15, target in the union on {sat}; satisfied "
              + ", ".join(f"{a} {v}" for a, v in per.items()))
        if name in ONLY_FAIL:
            failing = tuple(gid.split()[0] for gid, passed, _ in gates if not passed)
            clauses_ok = failing == ONLY_FAIL[name]
            bad += 0 if clauses_ok else 1
            print(f"         clauses failing: {failing} (expected exactly {ONLY_FAIL[name]}) "
                  f"{'ok' if clauses_ok else 'MISMATCH'}")
        for gid, passed, detail in gates:
            print(f"         {'PASS' if passed else 'FAIL'} {gid}: {detail[:200]}")
        for n_ in notes[:3]:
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

    # --- amendment-004: ONE fixture proves BOTH halves of the CRASHED finding, so neither half can
    # move silently. (a) the union arithmetic reads the void as a satisfaction — the line
    # amendment-003 names; (b) the verdict never gets that far, because the record is a schema error
    # (asserted in the ERRORS loop above). If a future gate learns to read a CRASHED record, (a)
    # becomes live rather than academic, and this block says so.
    void_name = "results_fixture_error_crashed_void_control.json"
    void_res = json.loads((FIXTURES / void_name).read_text())
    void_draw = void_res["tasks"]["J-01"]["draws"]["6"]
    ep = gate.union_endpoint(void_draw, props)
    void_sat = bool(ep["satisfied"][gate.CONTROL])
    bad += 0 if void_sat else 1
    print(f"[{'ok' if void_sat else 'FAIL'}] void arithmetic (unreachable in a verdict): "
          f"evaluable={ep['evaluable']} union={ep['union']} target_in_union={ep['has_target']} "
          f"satisfied={ep['satisfied']}")
    alt = json.loads((FIXTURES / void_name).read_text())
    alt["tasks"]["J-01"]["draws"]["6"]["hot"][gate.CONTROL]["recorded_vector"] = {p: False for p in props}
    ep2 = gate.union_endpoint(alt["tasks"]["J-01"]["draws"]["6"], props)
    void_made = void_sat and not ep2["satisfied"][gate.CONTROL] and not ep2["has_target"]
    bad += 0 if void_made else 1
    print(f"[{'ok' if void_made else 'FAIL'}] ...and the void MANUFACTURES it: with that same record's "
          f"vector forced all-false, satisfied[{gate.CONTROL}]={ep2['satisfied'][gate.CONTROL]}, "
          f"target_in_union={ep2['has_target']}")

    # The seal wrapper is exercised on the real frozen tree, not on a fixture.
    rc, out = run_main(gate, EXP / "results.template_013.json")
    unpinned_ok = rc == 3
    bad += 0 if unpinned_ok else 1
    print(f"[{'ok' if unpinned_ok else 'FAIL'}] results.template_013.json (nulls): exit={rc} "
          f"(expected 3 — a template must never yield a verdict)")
    print(f"  seal line from that run: {[l for l in out.splitlines() if l.startswith('SEAL CHECK')]}")

    # The gate's own TAMPERED branch: a valid fixture against a one-bit-flipped /tmp copy of the
    # frozen tree must exit 3 and print no verdict. Nothing on disk in the lab is touched.
    import shutil
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        tmp_tasks = Path(td) / "tasks"
        shutil.copytree(gate.TASKS, tmp_tasks)
        victim = tmp_tasks / gate.freeze_exp013.SNAPSHOTS[0] / "app" / "ingestor.py"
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

    # A LIVE record without the replay instrument must refuse to be judged (brief section 10.3):
    # the gate never invents the ground truth it cannot derive. Proven by hiding the module.
    live = json.loads((FIXTURES / "results_fixture_graduate_union_5_of_15_vs_0.json").read_text())
    live.pop("_fixture", None)
    live["meta"]["verification_mode"] = "live"
    real_diag, gate.diag_exp013 = gate.diag_exp013, None
    try:
        raised = None
        try:
            gate.evaluate(live, source_path=EXP / "results.json")
        except ValueError as e:
            raised = e
    finally:
        gate.diag_exp013 = real_diag
    missing_ok = raised is not None and "diag_exp013" in str(raised)
    bad += 0 if missing_ok else 1
    print(f"[{'ok' if missing_ok else 'FAIL'}] live record without the replay instrument: "
          f"{'refused' if missing_ok else 'NOT refused'} — "
          f"{str(raised)[:110] if raised else 'the gate judged it anyway'}")

    print(f"\n{'ALL FIXTURES MATCH' if bad == 0 else f'{bad} FIXTURE(S) MISMATCHED'}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
