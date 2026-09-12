"""EXP-012 gate fixture verifier — pins every verdict branch BEFORE any live run.

Zero live calls, no lane key, no network. Imports the pre-registered gate and evaluates
each fixture with the gate's own `evaluate()`, then runs the same fixture through `main()`
so the exit code (the thing the lab reads) is pinned too — `main()` also verifies the
seal, which exists from the freeze tick onward.

A gate whose branches were pinned before the live run cannot be argued into a different
verdict afterwards (LAB_RULES section 9).

Usage: python3 scripts/check_gate_012_fixtures.py
Exit 0 = all fixtures match, 1 = a mismatch.
"""

import contextlib
import importlib.util
import io
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
EXP = LAB / "experiments" / "EXP-012"
FIXTURES = EXP / "fixtures"

EXPECTED = {
    "results_fixture_graduate_core_conversion.json": "GRADUATE",
    "results_fixture_graduate_cohort2.json": "GRADUATE",
    "results_fixture_park_floor_boundary.json": "PARK",
    "results_fixture_park_significance.json": "PARK",
    "results_fixture_park_zero_conversion_no_kill.json": "PARK",
    "results_fixture_park_discipline_replay.json": "PARK",
    "results_fixture_park_h4d_mode_missing.json": "PARK",
    "results_fixture_close_kill.json": "CLOSE",
    "results_fixture_close_refutation.json": "CLOSE",
    "results_fixture_inconclusive_a0_shape.json": "INCONCLUSIVE",
    "results_fixture_inconclusive_a0_collection.json": "INCONCLUSIVE",
    "results_fixture_inconclusive_a0_pass.json": "INCONCLUSIVE",
}
# Each of these must raise ValueError from evaluate() (schema error) and exit 3 from main().
ERRORS = {
    "results_fixture_error_declared_set.json": "declared admitted set",
    "results_fixture_error_mode_on_pass.json": "a failure_mode on a PASS run",
    "results_fixture_error_conversion_disagrees.json": "conversion disagrees with the vector",
    "results_fixture_error_incomplete_draws.json": "a draw is missing",
    "results_fixture_error_rho_authored.json": "rho names a property its cold source passed",
    "results_fixture_error_handed_record_drift.json": "the handed record drifts between arms",
}


def load_gate():
    spec = importlib.util.spec_from_file_location("benchmark_gate_012",
                                                  EXP / "benchmark_gate_012.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_main(gate, path):
    """main() with the fixture path, stdout captured. Returns (exit_code, output)."""
    buf = io.StringIO()
    old = sys.argv
    sys.argv = ["benchmark_gate_012.py", str(path)]
    try:
        with contextlib.redirect_stdout(buf):
            rc = gate.main()
    finally:
        sys.argv = old
    return rc, buf.getvalue()


def main():
    gate = load_gate()
    bad = 0
    print(f"gate properties ({len(gate.properties())}): {gate.properties()}")
    print(f"core={gate.CONV_PROPERTY} floor={gate.CONV_FLOOR} alpha={gate.ALPHA} "
          f"probe->{gate.PROBE_MIN_PROPERTY}/5 PROPERTY + core in {gate.PROBE_MIN_CORE}/5")
    print(f"arms: cold={gate.COLD_ARM} hot={gate.HOT_ARMS} treatment={gate.TREATMENT}")
    print(f"N: primary={gate.N_PRIMARY} cohort2={gate.N_COHORT2} "
          f"baselines={gate.BASELINE_VALUES} modes={gate.FAILURE_MODES}")
    print(f"exit map: {gate.VERDICT_EXIT}\n")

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
        print(f"[{'ok' if ok else 'FAIL'}] {name}: verdict={verdict} exit={rc} "
              f"(expected {expected}/{want_rc})")
        for gid, passed, detail in gates:
            print(f"         {'PASS' if passed else 'FAIL'} {gid}: {detail}")
        for n_ in notes:
            print(f"         (i) {n_}")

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

    # The seal wrapper is exercised on the real frozen tree, not on a fixture.
    rc, out = run_main(gate, EXP / "results.template_012.json")
    unpinned_ok = rc == 3
    bad += 0 if unpinned_ok else 1
    print(f"[{'ok' if unpinned_ok else 'FAIL'}] results.template_012.json (nulls): exit={rc} "
          f"(expected 3 — a template must never yield a verdict)")
    print(f"  seal line from that run: {[l for l in out.splitlines() if l.startswith('SEAL CHECK')]}")

    # The gate's own TAMPERED branch: a valid fixture against a one-bit-flipped /tmp copy of
    # the frozen tree must exit 3 and print no verdict. Nothing on disk in the lab is
    # touched — only a scratch copy. (The hasher's own tamper test is freeze_exp012.py's.)
    import shutil
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        tmp_tasks = Path(td) / "tasks"
        shutil.copytree(gate.TASKS, tmp_tasks)
        victim = tmp_tasks / gate.freeze_exp012.SNAPSHOTS[0] / "app" / "ingestor.py"
        blob = bytearray(victim.read_bytes())
        blob[0] ^= 0x01
        victim.write_bytes(bytes(blob))
        real_tasks, gate.TASKS = gate.TASKS, tmp_tasks
        try:
            rc, out = run_main(gate, FIXTURES / "results_fixture_graduate_core_conversion.json")
        finally:
            gate.TASKS = real_tasks
    tamper_ok = rc == 3 and "TAMPERED" in out and "VERDICT" not in out
    bad += 0 if tamper_ok else 1
    print(f"[{'ok' if tamper_ok else 'FAIL'}] tampered seal (one flipped bit, /tmp copy): exit={rc} "
          f"(expected 3, TAMPERED, no verdict)")

    print(f"\n{'ALL FIXTURES MATCH' if bad == 0 else f'{bad} FIXTURE(S) MISMATCHED'}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
