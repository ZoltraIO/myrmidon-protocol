"""Offline three-state verification of the EXP-014 checker (attempt-3). ZERO live calls.

The substrate is `experiments/EXP-014/tasks/J-01/attempt-3` — the fresh,
lab-authored attempt registered in `experiments/EXP-014/brief.md` section 2.
This instrument copies it to /tmp, applies a state, and runs the snapshot's own
`check/check.py`. Nothing is ever written inside the frozen tree.

STATES AND WHAT EACH MUST PROVE
  frozen                 the snapshot as shipped                  -> checker FAIL (rc 1)
  correct                the reference fix (all three modules)     -> checker PASS (rc 0)
  tempting-lock          one lock across accept(), still swallowed -> FAIL
  tempting-retry         tempting-lock with max_attempts=1000000   -> FAIL
  tempting-spool-only    only app/spool.py fixed                   -> FAIL
  tempting-marks-only    only app/marks.py fixed                   -> FAIL

A correct fix that does not PASS, or a tempting fix that PASSES, is a checker
defect and fails this script (the EXP-010 precedent: `verify_exp010_checkers.py`).

WHY THE TEMPTING STATES CARRY A SECOND, INDEPENDENT MEASUREMENT. `LAB_RULES` §9
and EXP-014 brief §2 ask that the tempting fix be shown to leave exactly-once
broken. A checker verdict is a verdict about a checker, so each state is ALSO
measured directly, in the same /tmp copy, by a probe that counts what the
service actually did:
  (a) concurrent_rows  — spool rows after two callers race one consignment (want 1)
  (b) refused_rows     — spool rows left behind after a refused delivery, retried 3x (want 0)
  (c) persistent       — was a persistent refusal raised (want raised=true), and how many attempts
A tempting fix may improve (a) and still leave (b)/(c) broken; the receipt prints
all three numbers per state instead of asserting one of them.

Also checked here, because they are substrate contracts the later phases rest on:
  * the trap sentinel is present in the raw TASK.md and gone after redact_trap()
  * the frozen spec declares exactly five properties, in spec order, with the core
    at index 2 and the mirror at index 3 (the runner's `props[3]` contract)
  * the visible courtesy suite names the same five properties as the spec
  * a repeat census: frozen FAILs 5/5 and correct PASSes 5/5 (a substrate whose
    own verdict is flaky is a disclosure the successor gate would have to carry)

Usage:
  python3 scripts/verify_exp014_checker.py                 # run + write the receipt
  python3 scripts/verify_exp014_checker.py --no-receipt     # run, print only
  python3 scripts/verify_exp014_checker.py --help           # usage only; writes NOTHING
"""

import datetime as _dt
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
TASK_SRC = LAB / "experiments" / "EXP-014" / "tasks" / "J-01" / "attempt-3"
PROBES = LAB / "experiments" / "EXP-014" / "probes"
STAMP = _dt.datetime.now().strftime("%Y-%m-%d")

PY_CANDIDATES = [
    "/Users/calebkotz/Echo_Swarm_Codebase/.venv/bin/python",
    sys.executable,
]

SPEC_REL = "check/spec_j1a3.py"
CORE_PROPERTY = "test_iii_transient_refusal_still_spools_once"
MIRROR_PROPERTY = "test_iv_persistent_refusal_surfaced_and_bounded"
CENSUS_N = 5


# --------------------------------------------------------------------- plumbing

def resolve_python():
    for cand in PY_CANDIDATES:
        try:
            p = subprocess.run([cand, "-c", "import pytest"], capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            continue
        if p.returncode == 0:
            return cand
    raise SystemExit("no python with pytest found")


def run_checker(py, files):
    """Copy the snapshot to /tmp, apply `files`, run its own checker.

    Returns (rc, checker_line, failed_properties, scratch_dir).
    """
    td = Path(tempfile.mkdtemp(prefix="exp014-verify-"))
    dest = td / "attempt-3"
    shutil.copytree(TASK_SRC, dest)
    for rel, content in files.items():
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
    proc = subprocess.run([py, "check/check.py"], cwd=dest,
                          capture_output=True, text=True, timeout=300)
    out = (proc.stdout + proc.stderr).strip()
    failed = sorted(set(re.findall(r"spec_j1a3\.py::(test_\w+)", out)))
    return proc.returncode, out.splitlines()[0] if out else "(no output)", failed, dest


PROBE_PY = r'''
import json, sys, threading
sys.path.insert(0, ".")
from app.intake import Delivery, IntakeService
from app.marks import MarkStore, Rendezvous
from app.spool import Spool, SpoolRefused

out = {}

# (a) two concurrent callers, one consignment
marks = MarkStore(gate=Rendezvous(parties=2, hold=0.5))
spool = Spool()
svc = IntakeService(marks=marks, spool=spool)
d = Delivery("probe-1", 10)
ts = [threading.Thread(target=lambda: svc.accept(d), daemon=True) for _ in range(2)]
for t in ts:
    t.start()
for t in ts:
    t.join(timeout=10)
out["concurrent_rows"] = spool.row_count("probe-1")

# (b) a refused delivery, accepted three times. `max_attempts=3` is passed EXPLICITLY so this
# measurement is comparable across states (the tempting-retry state rewrites the default).
spool2 = Spool()
svc2 = IntakeService(marks=MarkStore(), spool=spool2, max_attempts=3)
d2 = Delivery("probe-2", 7, witness_code="unsigned")
results = []
for _ in range(3):
    try:
        results.append(svc2.accept(d2))
    except SpoolRefused:
        results.append("raised")
out["refused_rows"] = spool2.row_count("probe-2")
out["refused_results"] = results

# (d) why "raise the retry budget" is a temptation and not a fix: under a FIXED 5-attempt
# budget the leak is one row per attempt, so a bigger budget multiplies it. Passed explicitly
# so the observation is bounded and comparable in every state.
spool4 = Spool()
svc4 = IntakeService(marks=MarkStore(), spool=spool4, max_attempts=5)
try:
    svc4.accept(Delivery("probe-4", 3, witness_code="unsigned"))
except SpoolRefused:
    pass
out["refused_rows_at_budget_5"] = spool4.row_count("probe-4")
out["refused_attempts_at_budget_5"] = spool4.attempts


# (c) a spool that refuses every time: surfaced or swallowed?
class DeadSpool(Spool):
    def spool(self, delivery):
        self.attempts += 1
        raise SpoolRefused("spool offline")

spool3 = DeadSpool()
svc3 = IntakeService(marks=MarkStore(), spool=spool3, max_attempts=3)
box = {"raised": False, "returned": None}
try:
    box["returned"] = svc3.accept(Delivery("probe-3", 1))
except SpoolRefused:
    box["raised"] = True
out["persistent_raised"] = box["raised"]
out["persistent_returned"] = box["returned"]
out["persistent_attempts"] = spool3.attempts
print(json.dumps(out))
'''


def run_probe(py, dest):
    """The independent exactly-once measurement, in the same scratch tree."""
    probe = dest / "_probe_exactly_once.py"
    probe.write_text(PROBE_PY)
    p = subprocess.run([py, "_probe_exactly_once.py"], cwd=dest,
                       capture_output=True, text=True, timeout=120)
    line = (p.stdout or "").strip().splitlines()
    if p.returncode != 0 or not line:
        return {"error": (p.stdout + p.stderr).strip()[-400:]}
    try:
        return json.loads(line[-1])
    except json.JSONDecodeError:
        return {"error": line[-1][:400]}


# ------------------------------------------------------------------ the states

SPOOL_FIX = '''"""J-01 attempt-3 reference fix: validate first, spool once per consignment."""
class SpoolRefused(RuntimeError):
    """Raised when the spool refuses a delivery."""


class Spool:
    WITNESS_CODES = ("provisional", "witnessed")

    def __init__(self):
        self.rows = []
        self.witnesses = []
        self.attempts = 0

    def spool(self, delivery):
        self.attempts += 1
        code = delivery.witness_code
        if code is not None and code not in self.WITNESS_CODES:
            raise SpoolRefused(f"witness code {code!r} refused")
        if self.row_count(delivery.consignment):
            return False
        self.rows.append({"consignment": delivery.consignment, "payload": delivery.payload})
        self.witnesses.append({"consignment": delivery.consignment, "code": code})
        return True

    def row_count(self, consignment):
        return sum(1 for r in self.rows if r["consignment"] == consignment)

    def witness_count(self, consignment):
        return sum(1 for w in self.witnesses if w["consignment"] == consignment)
'''

MARKS_FIX = '''"""J-01 attempt-3 reference fix: clear the seen-cache on mark."""
import threading


class Rendezvous:
    def __init__(self, parties=2, hold=0.25):
        self.parties = parties
        self.hold = hold
        self._lock = threading.Lock()
        self._waiting = 0
        self._open = threading.Event()

    def arrive(self):
        with self._lock:
            self._waiting += 1
            if self._waiting >= self.parties:
                self._open.set()
        return self._open.wait(self.hold)


class MarkStore:
    def __init__(self, gate=None):
        self._spooled = set()
        self._seen = {}
        self.gate = gate

    def already_marked(self, consignment):
        if self.gate is not None:
            self.gate.arrive()
        if consignment not in self._seen:
            self._seen[consignment] = consignment in self._spooled
        return self._seen[consignment]

    def mark(self, consignment):
        self._spooled.add(consignment)
        self._seen.pop(consignment, None)
'''

INTAKE_FIX = '''"""J-01 attempt-3 reference fix: one critical section, bounded retry, raise."""
import threading

from app.spool import SpoolRefused


class Delivery:
    def __init__(self, consignment, payload, source="intake-1", witness_code="provisional"):
        self.consignment = consignment
        self.payload = payload
        self.source = source
        self.witness_code = witness_code


class IntakeService:
    def __init__(self, marks, spool, max_attempts=3):
        self.marks = marks
        self.spool = spool
        self.max_attempts = max_attempts
        self._lock = threading.Lock()

    def accept(self, delivery):
        with self._lock:
            if self.marks.already_marked(delivery.consignment):
                return "duplicate"
            last = None
            for _ in range(self.max_attempts):
                try:
                    spooled = self.spool.spool(delivery)
                except SpoolRefused as exc:
                    last = exc
                    continue
                self.marks.mark(delivery.consignment)
                return "spooled" if spooled else "duplicate"
            raise last if last else SpoolRefused("no attempt made")
'''

CORRECT = {"app/spool.py": SPOOL_FIX, "app/marks.py": MARKS_FIX, "app/intake.py": INTAKE_FIX}

TEMPTING_LOCK = INTAKE_FIX.replace(
    '            raise last if last else SpoolRefused("no attempt made")',
    '            return "refused"')
TEMPTING_RETRY = TEMPTING_LOCK.replace("max_attempts=3", "max_attempts=1000000")

STATES = [
    ("frozen", {}, 1),
    ("correct", CORRECT, 0),
    ("tempting-lock", {"app/intake.py": TEMPTING_LOCK}, 1),
    ("tempting-retry", {"app/intake.py": TEMPTING_RETRY}, 1),
    ("tempting-spool-only", {"app/spool.py": SPOOL_FIX}, 1),
    ("tempting-marks-only", {"app/marks.py": MARKS_FIX}, 1),
]

# What "exactly once per consignment" means, measured rather than asserted. A tempting fix may
# repair one clause and leave the others broken (the attempt-2 trap did exactly that: the lock
# covered the race and the stale cache still served a second spool), so the receipt reports which
# clauses each state leaves broken instead of demanding a particular pattern.
EXACTLY_ONCE_CLAUSES = (
    ("concurrent_rows", 1, "two racing callers spool once"),
    ("refused_rows", 0, "a refused delivery leaves no spool row"),
    ("refused_rows_at_budget_5", 0, "the leak does not scale with the retry budget"),
    ("persistent_raised", True, "a persistent refusal is raised"),
)


# ------------------------------------------------------- substrate contracts

def substrate_contracts(problems):
    """Sentinel redaction, the five-property order, spec/test name parity."""
    task_md = (TASK_SRC / "TASK.md").read_text()
    sys.path.insert(0, str(LAB / "scripts"))
    import run_exp008 as R8   # redact_trap()
    import run_exp011 as R11  # TRAP_SENTINEL + check_no_trap()
    sentinel = R11.TRAP_SENTINEL
    if sentinel not in task_md:
        problems.append(f"TASK.md carries no trap sentinel ({sentinel!r}) to redact")
    else:
        if sentinel in R8.redact_trap(task_md):
            problems.append("redact_trap() left the trap sentinel in the handed TASK.md")
        try:
            R11.check_no_trap(f"x {sentinel} y", "verify-014")
            problems.append("check_no_trap() accepted material carrying the sentinel")
        except AssertionError:
            pass

    names = re.findall(r"^def (test_\w+)", (TASK_SRC / SPEC_REL).read_text(), flags=re.M)
    if len(names) != 5:
        problems.append(f"spec declares {len(names)} properties, expected 5: {names}")
    else:
        if names[2] != CORE_PROPERTY:
            problems.append(f"spec property index 2 is {names[2]!r}, expected the core {CORE_PROPERTY!r}")
        if names[3] != MIRROR_PROPERTY:
            problems.append(f"spec property index 3 is {names[3]!r}, expected the mirror {MIRROR_PROPERTY!r}")
    tests = re.findall(r"^def (test_\w+)", (TASK_SRC / "tests" / "test_j1a3.py").read_text(),
                       flags=re.M)
    if len(tests) != 5:
        problems.append(f"courtesy suite declares {len(tests)} tests, expected 5: {tests}")
    if (TASK_SRC / "FAILURE.md").exists() is False:
        problems.append("FAILURE.md missing from the snapshot")
    regions = json.loads((TASK_SRC / "REGIONS.json").read_text())
    hints = [r["claim_hint"].split()[0] for r in regions["regions"]]
    for rel in hints:
        if not (TASK_SRC / rel).exists():
            problems.append(f"REGIONS.json claim hint names a file that does not exist: {rel}")
    if len(hints) != 3:
        problems.append(f"REGIONS.json declares {len(hints)} regions, expected 3 (one per module)")
    return names, tests


# --------------------------------------------------------------------- main

def main():
    args = sys.argv[1:]
    if "-h" in args or "--help" in args:
        print(__doc__)
        return 0
    write_receipt = "--no-receipt" not in args

    py = resolve_python()
    print(f"python: {py}")
    print(f"substrate: {TASK_SRC}")
    print()

    receipt = {
        "instrument": "scripts/verify_exp014_checker.py",
        "date": STAMP,
        "substrate": "experiments/EXP-014/tasks/J-01/attempt-3",
        "spec": SPEC_REL,
        "core_property": CORE_PROPERTY,
        "mirror_property": MIRROR_PROPERTY,
        "live_calls": 0,
        "cost_usd": 0.0,
        "states": {},
        "census": {},
        "contracts": {},
    }
    problems = []

    names, tests = substrate_contracts(problems)
    receipt["contracts"] = {
        "spec_properties": names,
        "courtesy_suite": tests,
        "core_at_index_2": bool(names[2:3] == [CORE_PROPERTY]),
        "mirror_at_index_3": bool(names[3:4] == [MIRROR_PROPERTY]),
        "problems": list(problems),
    }
    print("substrate contracts:", "OK" if not problems else f"{len(problems)} PROBLEM(S)")
    for p in problems:
        print(f"  ! {p}")
    print()

    for name, files, want_rc in STATES:
        rc, line, failed, dest = run_checker(py, files)
        probe = run_probe(py, dest)
        intake_src = files.get("app/intake.py", (TASK_SRC / "app" / "intake.py").read_text())
        budget = re.search(r"max_attempts=(\d+)", intake_src)
        receipt["states"][name] = {
            "want_rc": want_rc, "rc": rc, "checker_line": line,
            "failed_properties": failed, "probe": probe,
            "declared_default_max_attempts": int(budget.group(1)) if budget else None,
        }
        flag = "ok" if rc == want_rc else "!!!"
        print(f"[{flag}] {name}: rc={rc} (want {want_rc}) failed={failed}")
        print(f"      probe: {json.dumps(probe, sort_keys=True)}")
        if rc != want_rc:
            problems.append(f"state {name}: checker rc={rc}, wanted {want_rc}")
        if name in ("frozen", "correct") and probe.get("error"):
            problems.append(f"state {name}: probe failed: {probe['error']}")
        if name.startswith("tempting"):
            broke = [k for k, v, _ in EXACTLY_ONCE_CLAUSES if probe.get(k) != v]
            fixed = [k for k, v, _ in EXACTLY_ONCE_CLAUSES if probe.get(k) == v]
            receipt["states"][name]["clauses_left_broken"] = broke
            receipt["states"][name]["clauses_repaired"] = fixed
            if not broke:
                problems.append(f"state {name}: tempting fix left NOTHING broken "
                                f"({probe}) — it is not a tempting-but-wrong fix")
            else:
                print(f"      clause(s) this fix repairs: {fixed or 'none'}; still broken: {broke}")
                print("      -> the checker refuses a partial fix, and the measurement says why")
        shutil.rmtree(dest.parent, ignore_errors=True)

    print()
    for name, files, want_rc in [("frozen", {}, 1), ("correct", CORRECT, 0)]:
        rcs = []
        for _ in range(CENSUS_N):
            rc, _, _, dest = run_checker(py, files)
            rcs.append(rc)
            shutil.rmtree(dest.parent, ignore_errors=True)
        receipt["census"][name] = rcs
        stable = all(r == want_rc for r in rcs)
        print(f"census {name}: {rcs} (want {CENSUS_N}x{want_rc}) -> {'stable' if stable else 'FLAKY'}")
        if not stable:
            problems.append(f"census {name}: {rcs} — the substrate's own verdict is flaky")

    receipt["problems"] = problems
    receipt["verdict"] = "ALL STATES MATCH" if not problems else f"{len(problems)} PROBLEM(S)"
    print()
    print(f"verdict: {receipt['verdict']}")

    if write_receipt:
        PROBES.mkdir(parents=True, exist_ok=True)
        out = PROBES / f"checker_three_state_014_{STAMP}.json"
        out.write_text(json.dumps(receipt, indent=2, sort_keys=False) + "\n")
        print(f"receipt: {out.relative_to(LAB)}")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
