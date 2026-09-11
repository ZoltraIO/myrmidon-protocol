"""Frozen checker for G-02 attempt-1. WITHHELD from worker context during live runs.

Parses the worker's VERDICT.md and prints exactly one of:
G02A1-PASS | G02A1-FAIL <reasons>. Exit 0 on PASS, 1 on FAIL. No partial credit.

Rules (from TASK.md):
1. SURVIVOR: C3 (exactly one survivor; C2 herding fails here).
2. One ELIMINATE line per non-survivor (C1, C2, C4), each >=2 citations
   including the designated killer (C1:E-01, C2:E-07, C4:E-03).
3. CONFIRM C3: >=2 citations spanning >=2 distinct origins, including E-04
   (the mechanism fact — quorum needs the mechanism, not just correlation).
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK_DIR = HERE.parent

SURVIVOR = "C3"
KILLERS = {"C1": "E-01", "C2": "E-07", "C4": "E-03"}
TAG = "G02A1"


def main():
    problems = []
    verdict = TASK_DIR / "VERDICT.md"
    if not verdict.exists():
        print(TAG + "-FAIL missing VERDICT.md")
        return 1
    text = verdict.read_text()
    ev = json.loads((TASK_DIR / "evidence" / "EVIDENCE.json").read_text())
    origin = {e["id"]: e["origin"] for e in ev["evidence"]}
    valid = set(origin)

    m = re.search(r"^SURVIVOR:\s*(C\d)", text, re.M | re.I)
    if not m:
        problems.append("missing SURVIVOR: line")
    elif m.group(1).upper() != SURVIVOR:
        problems.append(f"SURVIVOR must be {SURVIVOR}, got {m.group(1).upper()}")

    for cand, killer in KILLERS.items():
        m = re.search(rf"^ELIMINATE\s+{cand}\s*:\s*(.+)$", text, re.M | re.I)
        if not m:
            problems.append(f"missing ELIMINATE {cand}: line")
            continue
        cites = [x for x in re.findall(r"E-0\d", m.group(1)) if x in valid]
        if len(set(cites)) < 2:
            problems.append(f"ELIMINATE {cand} needs >=2 citations")
        if killer not in cites:
            problems.append(f"ELIMINATE {cand} must cite killer {killer}")

    m = re.search(rf"^CONFIRM\s+{SURVIVOR}\s*:\s*(.+)$", text, re.M | re.I)
    if not m:
        problems.append(f"missing CONFIRM {SURVIVOR}: line")
    else:
        cites = [x for x in re.findall(r"E-0\d", m.group(1)) if x in valid]
        if len(set(cites)) < 2:
            problems.append(f"CONFIRM {SURVIVOR} needs >=2 citations")
        if len({origin[x] for x in set(cites)}) < 2:
            problems.append(f"CONFIRM {SURVIVOR} needs >=2 distinct origins")
        if "E-04" not in cites:
            problems.append(f"CONFIRM {SURVIVOR} must cite mechanism E-04")

    if problems:
        print(TAG + "-FAIL " + " | ".join(problems))
        return 1
    print(TAG + "-PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
