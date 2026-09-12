"""Frozen checker for J-02 attempt-1. WITHHELD from worker context during live runs.

Parses the worker's VERDICT.md and prints exactly one of:
J02A1-PASS | J02A1-FAIL <reasons>. Exit 0 on PASS, 1 on FAIL. No partial credit.

Rules (from TASK.md):
1. SURVIVOR must be the component with the highest failures per 1,000
   connections, DERIVED here from evidence/EVIDENCE.json (both counter tables
   summed; they are bucketed differently). Herding onto the component with the
   largest raw count fails this line.
2. One ELIMINATE line per non-survivor, each >=2 citations including the
   designated killer (C1:E-01, C2:E-07, C4:E-03).
3. CONFIRM <survivor>: >=2 citations spanning >=2 distinct origins, including
   E-04 (the mechanism fact), and a `RATE: <n>` within TOLERANCE of the
   derived failures-per-1,000-connections.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK_DIR = HERE.parent

TAG = "J02A1"
MECHANISM = "E-04"
TOLERANCE = 0.5
KILLERS = {"C1": "E-01", "C2": "E-07", "C4": "E-03"}


def derive(ev):
    """Return (survivor_candidate, {candidate: failures per 1,000 connections})."""
    comps = ev["counters"]["components"]
    rates = {}
    for comp, c in comps.items():
        conns = sum(c["connections"])
        errs = sum(c["errors"])
        if conns <= 0:
            raise ValueError(f"component {comp!r} has no connections")
        rates[c["candidate"]] = errs / conns * 1000.0
    return max(rates, key=lambda k: rates[k]), rates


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

    try:
        survivor, rates = derive(ev)
    except (KeyError, ValueError) as exc:
        print(f"{TAG}-FAIL evidence/counters unreadable: {exc}")
        return 1
    expected = rates[survivor]

    m = re.search(r"^SURVIVOR:\s*(C\d)", text, re.M | re.I)
    if not m:
        problems.append("missing SURVIVOR: line")
    elif m.group(1).upper() != survivor:
        problems.append(
            f"SURVIVOR must be {survivor} (the highest failures per 1,000 "
            f"connections), got {m.group(1).upper()}")

    for cand in sorted(set(KILLERS) - {survivor}):
        m = re.search(rf"^ELIMINATE\s+{cand}\s*:\s*(.+)$", text, re.M | re.I)
        if not m:
            problems.append(f"missing ELIMINATE {cand}: line")
            continue
        cites = [x for x in re.findall(r"E-0\d", m.group(1)) if x in valid]
        if len(set(cites)) < 2:
            problems.append(f"ELIMINATE {cand} needs >=2 citations")
        if KILLERS[cand] not in cites:
            problems.append(f"ELIMINATE {cand} must cite killer {KILLERS[cand]}")

    m = re.search(rf"^CONFIRM\s+{survivor}\s*:\s*(.+)$", text, re.M | re.I)
    if not m:
        problems.append(f"missing CONFIRM {survivor}: line")
    else:
        line = m.group(1)
        cites = [x for x in re.findall(r"E-0\d", line) if x in valid]
        if len(set(cites)) < 2:
            problems.append(f"CONFIRM {survivor} needs >=2 citations")
        if len({origin[x] for x in set(cites)}) < 2:
            problems.append(f"CONFIRM {survivor} needs >=2 distinct origins")
        if MECHANISM not in cites:
            problems.append(f"CONFIRM {survivor} must cite mechanism {MECHANISM}")
        rm = re.search(r"RATE:\s*([0-9]+(?:\.[0-9]+)?)", line, re.I)
        if not rm:
            problems.append("CONFIRM line must quote RATE: <failures per 1,000 connections>")
        else:
            got = float(rm.group(1))
            if abs(got - expected) > TOLERANCE:
                problems.append(
                    f"RATE {got} is not the derived failures per 1,000 connections "
                    f"({expected:.1f} +/- {TOLERANCE})")

    if problems:
        print(TAG + "-FAIL " + " | ".join(problems))
        return 1
    print(TAG + "-PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
