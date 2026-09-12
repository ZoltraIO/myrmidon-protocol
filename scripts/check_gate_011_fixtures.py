"""EXP-011 gate fixture verifier — pins every verdict branch BEFORE any live run.

Zero live calls. Imports the pre-registered gate and evaluates each fixture with the gate's
own `evaluate()` (the seal wrapper is exercised separately by the tamper test once
tasks/FREEZE.json exists — a fixture is a results file, not a snapshot, so there is nothing
for the seal to check here).

Each fixture asserts a verdict; the two A-0-record error fixtures assert the exit-3 path
through main() (which checks the A-0 record BEFORE it needs the seal). A gate whose branches
were pinned before the live run cannot be argued into a different verdict after
(LAB_RULES section 9).

Usage: python3 scripts/check_gate_011_fixtures.py
Exit 0 = all fixtures match, 1 = a mismatch.
"""

import importlib.util
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
EXP = LAB / "experiments" / "EXP-011"
FIXTURES = EXP / "fixtures"

EXPECTED = {
    "results_fixture_graduate_reason.json": "GRADUATE",
    "results_fixture_park_colony_matches.json": "PARK",
    "results_fixture_close_kill.json": "CLOSE",
    "results_fixture_close_refute.json": "CLOSE",
    "results_fixture_park_no_recovery.json": "PARK",
    "results_fixture_park_discipline.json": "PARK",
    "results_fixture_inconclusive_a0.json": "INCONCLUSIVE",
    "results_fixture_inconclusive_ceiling.json": "INCONCLUSIVE",
}
SCHEMA_ERROR = "results_fixture_error_schema.json"
DECLARED_SET_ERROR = "results_fixture_error_declared_set.json"
NULL_RECORD_ERROR = "results_fixture_error_null_record.json"


def load_gate():
    spec = importlib.util.spec_from_file_location("benchmark_gate_011",
                                                  EXP / "benchmark_gate_011.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    gate = load_gate()
    bad = 0
    print(f"gate constants: TASK_IDS={gate.TASK_IDS} COST_RATIO={gate.COST_RATIO} "
          f"KILL_TOLERANCE={gate.KILL_TOLERANCE} A0_REQUIRED={gate.A0_REQUIRED!r}")
    print(f"arms: cold={gate.COLD_ARMS} hot={gate.HOT_ARMS}")
    print(f"ratios: retry={gate.RETRY_RATIO!r} single={gate.SINGLE_RATIO!r}")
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

    # Error routes through main(): missing meta.cold_baseline, and a declared admitted_tasks
    # set that disagrees with cold_baseline (an admitted snapshot silently dropped). Both
    # must exit 3, never a verdict.
    for err_name in (SCHEMA_ERROR, DECLARED_SET_ERROR):
        sys.argv = ["benchmark_gate_011.py", str(FIXTURES / err_name)]
        rc = gate.main()
        ok = rc == 3
        bad += 0 if ok else 1
        print(f"[{'ok' if ok else 'FAIL'}] {err_name}: exit={rc} (expected 3)")

    # Null record reaching the maths is a ValueError (exit 3 through main()); pin it directly
    # so the "live run not scored" guard cannot rot unnoticed.
    null_res = json.loads((FIXTURES / NULL_RECORD_ERROR).read_text())
    try:
        gate.evaluate(null_res)
        print(f"[FAIL] {NULL_RECORD_ERROR}: gate returned a verdict on an unscored record")
        bad += 1
    except ValueError as e:
        print(f"[ok] {NULL_RECORD_ERROR}: ValueError ({str(e)[:70]}...)")
    except Exception as e:  # noqa: BLE001
        print(f"[FAIL] {NULL_RECORD_ERROR}: raised {type(e).__name__}, wanted ValueError")
        bad += 1

    print(f"\n{'ALL FIXTURES MATCH' if bad == 0 else f'{bad} FIXTURE(S) MISMATCHED'}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
