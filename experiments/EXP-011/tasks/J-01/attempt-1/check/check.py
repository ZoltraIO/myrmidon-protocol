"""Frozen checker for J-01 attempt-1. WITHHELD from worker context during live runs.

Runs the decisive spec (check/spec_j1a1.py) in a subprocess with a hard timeout
and prints exactly one of: J01A1-PASS | J01A1-FAIL <failed test ids>.
Exit code 0 on PASS, 1 on FAIL. No partial credit.

The decisive spec lives under check/ on purpose: check/ is withheld from every
runner and the runner's file-application path can only write the app/ files
named in REGIONS.json, so the spec cannot be edited by the thing it grades.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK_DIR = HERE.parent
TAG = "J01A1"
TESTS = "check/spec_j1a1.py"

VENV_CANDIDATES = [
    sys.executable,
    "/Users/calebkotz/Echo_Swarm_Codebase/.venv/bin/python",
]


def resolve_python():
    for cand in VENV_CANDIDATES:
        try:
            proc = subprocess.run([cand, "-c", "import pytest"],
                                  capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            continue
        if proc.returncode == 0:
            return cand
    return sys.executable


def main():
    py = resolve_python()
    proc = subprocess.run(
        [py, "-m", "pytest", TESTS, "-q", "-p", "no:cacheprovider"],
        cwd=TASK_DIR, capture_output=True, text=True, timeout=180,
    )
    out = proc.stdout + proc.stderr
    if proc.returncode == 0:
        print(TAG + "-PASS")
        return 0
    failed = [l.strip() for l in out.splitlines() if l.strip().startswith("FAILED")][:10]
    tail = [l.strip() for l in out.splitlines() if l.strip()][-3:]
    print(TAG + "-FAIL " + " | ".join(failed + ["SUMMARY: " + " / ".join(tail)]))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
