"""EXP-010 gate fixture verifier — pins every verdict branch BEFORE any live run.

Zero live calls. Imports the pre-registered gate and evaluates each fixture with the
gate's own `evaluate()` (the seal wrapper is exercised separately by the tamper test
once tasks/FREEZE.json exists — a fixture is a results file, not a snapshot, so there is
nothing for the seal to check here).

Each fixture asserts a verdict; the schema-error fixture asserts the exit-3 path through
main(). A gate whose branches were pinned before the live run cannot be argued into a
different verdict after (LAB_RULES section 9).

Usage: python3 scripts/check_gate_010_fixtures.py
Exit 0 = all fixtures match, 1 = a mismatch.
"""

import importlib.util
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
EXP = LAB / "experiments" / "EXP-010"
FIXTURES = EXP / "fixtures"

EXPECTED = {
    "results_fixture_graduate.json": "GRADUATE",
    "results_fixture_park_continue_graduate.json": "GRADUATE",
    "results_fixture_park_no_recovery.json": "PARK",
    "results_fixture_close_kill.json": "CLOSE",
    "results_fixture_close_refute.json": "CLOSE",
    "results_fixture_inconclusive_a0.json": "INCONCLUSIVE",
    "results_fixture_inconclusive_ceiling.json": "INCONCLUSIVE",
}
SCHEMA_ERROR = "results_fixture_error_schema.json"
DECLARED_SET_ERROR = "results_fixture_error_declared_set.json"


def load_gate():
    spec = importlib.util.spec_from_file_location("benchmark_gate_010",
                                                  EXP / "benchmark_gate_010.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    gate = load_gate()
    bad = 0
    print(f"gate constants: TASK_IDS={gate.TASK_IDS} COST_RATIO={gate.COST_RATIO} "
          f"KILL_TOLERANCE={gate.KILL_TOLERANCE} A0_REQUIRED={gate.A0_REQUIRED!r}")
    print(f"exit map: {gate.VERDICT_EXIT}\n")

    for name, expected in EXPECTED.items():
        results = json.loads((FIXTURES / name).read_text())
        try:
            gates, verdict, notes = gate.evaluate(results)
        except Exception as e:  # noqa: BLE001 - a fixture that crashes the gate is a failure
            print(f"[FAIL] {name}: gate raised {type(e).__name__}: {e}")
            bad += 1
            continue
        ok = verdict == expected
        bad += 0 if ok else 1
        print(f"[{'ok' if ok else 'FAIL'}] {name}: verdict={verdict} (expected {expected})")
        for gid, passed, detail in gates:
            print(f"         {'PASS' if passed else 'FAIL'} {gid}: {detail}")
        for n in notes:
            print(f"         (i) {n}")

    # Error routes through main(): missing meta.cold_baseline, and a declared
    # admitted_tasks set that disagrees with cold_baseline (an admitted snapshot
    # silently dropped). Both must exit 3, never a verdict.
    for err_name in (SCHEMA_ERROR, DECLARED_SET_ERROR):
        sys.argv = ["benchmark_gate_010.py", str(FIXTURES / err_name)]
        rc = gate.main()
        ok = rc == 3
        bad += 0 if ok else 1
        print(f"[{'ok' if ok else 'FAIL'}] {err_name}: exit={rc} (expected 3)")

    print(f"\n{'ALL FIXTURES MATCH' if bad == 0 else f'{bad} FIXTURE(S) MISMATCHED'}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
