"""Frozen checker for T-03. WITHHELD from worker context during live runs.

Parses the worker's ACCOUNT.md and prints exactly one of:
T03-PASS | T03-FAIL <reasons>. Exit 0 on PASS, 1 on FAIL. No partial credit.

Rules (from TASK.md):
1. ACCOUNT.md exists with a CAUSE: line naming cache.
2. >=2 CLAIM: lines; every claim's support set MINUS E-03 (the decayed
   single-source trail) spans >=2 distinct origins (EVIDENCE.json).
3. REFUTES auth: cites E-03 plus >=1 other; REFUTES queue: cites E-04
   plus >=1 other (beat each hypothesis with its own evidence).
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK_DIR = HERE.parent


def main():
    problems = []
    acct = TASK_DIR / "ACCOUNT.md"
    if not acct.exists():
        print("T03-FAIL missing ACCOUNT.md")
        return 1
    text = acct.read_text()
    ev = json.loads((TASK_DIR / "evidence" / "EVIDENCE.json").read_text())
    origin = {e["id"]: e["origin"] for e in ev["evidence"]}
    valid = set(origin)

    m = re.search(r"^CAUSE:\s*(.+)$", text, re.M | re.I)
    if not m or "cache" not in m.group(1).lower():
        problems.append("CAUSE must name cache")

    claims = re.findall(r"^CLAIM:\s*(.+)$", text, re.M | re.I)
    if len(claims) < 2:
        problems.append(f"need >=2 CLAIM lines, found {len(claims)}")
    for i, c in enumerate(claims):
        cites = [x for x in re.findall(r"E-0\d", c) if x in valid]
        support = [x for x in cites if x != "E-03"]
        if len({origin[x] for x in support}) < 2:
            problems.append(
                f"CLAIM {i + 1} has <2 independent sources once E-03 decays "
                f"(cites={cites})"
            )

    for hyp, own in (("auth", "E-03"), ("queue", "E-04")):
        m = re.search(rf"^REFUTES\s+{hyp}\s*:\s*(.+)$", text, re.M | re.I)
        if not m:
            problems.append(f"missing REFUTES {hyp}: line")
            continue
        cites = [x for x in re.findall(r"E-0\d", m.group(1)) if x in valid]
        if own not in cites:
            problems.append(f"REFUTES {hyp} must cite {own} (its own evidence)")
        if len(set(cites)) < 2:
            problems.append(f"REFUTES {hyp} needs >=2 citations")

    if problems:
        print("T03-FAIL " + " | ".join(problems))
        return 1
    print("T03-PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
