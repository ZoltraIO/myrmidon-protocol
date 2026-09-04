"""Frozen checker for T-01. WITHHELD from worker context during live runs.

Runs the frozen test file in a subprocess with a hard timeout (deadlock-safe)
and prints exactly one of: T01-PASS | T01-FAIL <failed test ids>.
Exit code 0 on PASS, 1 on FAIL. No partial credit.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK_DIR = HERE.parent

# Live runner must provide pytest. Resolution order: current interpreter,
# then known lab venvs. Recorded in tasks/FREEZE.json (runner contract).
VENV_CANDIDATES = [
    sys.executable,
    "/Users/calebkotz/Echo_Swarm_Codebase/.venv/bin/python",
]


def resolve_python():
    for cand in VENV_CANDIDATES:
        try:
            proc = subprocess.run(
                [cand, "-c", "import pytest"],
                capture_output=True,
                timeout=30,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if proc.returncode == 0:
            return cand
    return sys.executable


def main():
    py = resolve_python()
    proc = subprocess.run(
        [py, "-m", "pytest", "tests/test_r1.py", "-q", "-p", "no:cacheprovider"],
        cwd=TASK_DIR,
        capture_output=True,
        text=True,
        timeout=120,
    )
    out = proc.stdout + proc.stderr
    if proc.returncode == 0:
        print("T01-PASS")
        return 0
    failed = [l.strip() for l in out.splitlines() if l.strip().startswith("FAILED")][:10]
    tail = [l.strip() for l in out.splitlines() if l.strip()][-3:]
    print("T01-FAIL " + " | ".join(failed + ["SUMMARY: " + " / ".join(tail)]))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
