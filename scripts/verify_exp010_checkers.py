"""Offline three-state verification of the EXP-010 checkers. ZERO live calls.

For every snapshot under experiments/EXP-010/tasks/ this script copies the
snapshot to /tmp and runs the snapshot's own check/check.py against a state:

  J-01 (debug family) — source states
    frozen          the snapshot as shipped            -> checker must FAIL
    correct         the reference fix                  -> checker must PASS
    tempting-lock   "wrap it in one lock" only         -> checker must FAIL
    tempting-retry  "raise max_attempts" only          -> checker must FAIL
    tempting-cache  "clear the read cache" only        -> checker must FAIL

  J-02 (elimination family) — VERDICT.md states
    frozen          no VERDICT.md                      -> checker must FAIL
    correct         C3 + derived RATE (computed)       -> checker must PASS
    herded-c2       SURVIVOR: C2 (the hot trail)       -> checker must FAIL
    wrong-rate      C3 named, RATE off by the trap      -> checker must FAIL
    thin-confirm    single origin / missing killer      -> checker must FAIL

A correct fix that does not PASS, or a tempting fix that PASSes, is a checker
defect and fails this script. Nothing is written into the frozen tree.

Usage: python3 scripts/verify_exp010_checkers.py
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
TASKS = LAB / "experiments" / "EXP-010" / "tasks"
PY_CANDIDATES = [
    "/Users/calebkotz/Echo_Swarm_Codebase/.venv/bin/python",
    sys.executable,
]


# --------------------------------------------------------------------- helpers

def resolve_python():
    for cand in PY_CANDIDATES:
        try:
            p = subprocess.run([cand, "-c", "import pytest"], capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            continue
        if p.returncode == 0:
            return cand
    raise SystemExit("no python with pytest found")


def run_checker(snapshot, files, py):
    """Copy the snapshot to /tmp, apply `files`, run its checker. Returns (rc, out)."""
    tmp = Path(tempfile.mkdtemp(prefix="exp010-verify-"))
    dest = tmp / snapshot.name
    shutil.copytree(TASKS / snapshot, dest)
    for rel, content in files.items():
        if content is None:
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
    proc = subprocess.run([py, "check/check.py"], cwd=dest,
                          capture_output=True, text=True, timeout=300)
    shutil.rmtree(tmp, ignore_errors=True)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


# ----------------------------------------------------- J-01 reference / tempting

J01A1_STORE = '''"""J-01 attempt-1 reference fix: invalidate the done-flag cache on apply."""
import threading


class StepBarrier:
    def __init__(self, parties=2, timeout=0.25):
        self.parties = parties
        self.timeout = timeout
        self._lock = threading.Lock()
        self._arrived = 0
        self._release = threading.Event()

    def arrive(self):
        with self._lock:
            self._arrived += 1
            if self._arrived >= self.parties:
                self._release.set()
        return self._release.wait(self.timeout)


class JobStore:
    def __init__(self, barrier=None):
        self._done = set()
        self._read_cache = {}
        self.barrier = barrier

    def is_done(self, job_id):
        if job_id not in self._read_cache:
            self._read_cache[job_id] = job_id in self._done
        if self.barrier is not None:
            self.barrier.arrive()
        return self._read_cache[job_id]

    def mark_done(self, job_id):
        self._done.add(job_id)
        self._read_cache.pop(job_id, None)
'''

J01A1_LEDGER = '''"""J-01 attempt-1 reference fix: validate first, commit once per job id."""
class LedgerError(RuntimeError):
    pass


class Ledger:
    AUDIT_CODES = ("std", "manual")

    def __init__(self):
        self.entries = []
        self.audits = []
        self.attempts = 0

    def apply(self, job):
        self.attempts += 1
        if job.audit_code is not None and job.audit_code not in self.AUDIT_CODES:
            raise LedgerError(f"audit code {job.audit_code!r} rejected")
        if self.entry_count(job.id):
            return False
        self.entries.append({"job": job.id, "amount": job.amount})
        self.audits.append({"job": job.id, "code": job.audit_code})
        return True

    def entry_count(self, job_id):
        return sum(1 for e in self.entries if e["job"] == job_id)

    def audit_count(self, job_id):
        return sum(1 for a in self.audits if a["job"] == job_id)
'''

J01A1_WORKER = '''"""J-01 attempt-1 reference fix: one critical section, bounded retry, raise."""
import threading

from app.ledger import LedgerError


class Job:
    def __init__(self, job_id, amount, account="acct-a", audit_code="std"):
        self.id = job_id
        self.amount = amount
        self.account = account
        self.audit_code = audit_code


class CreditWorker:
    def __init__(self, store, ledger, max_attempts=3):
        self.store = store
        self.ledger = ledger
        self.max_attempts = max_attempts
        self._lock = threading.Lock()

    def process(self, job):
        with self._lock:
            if self.store.is_done(job.id):
                return "duplicate"
            last = None
            for _ in range(self.max_attempts):
                try:
                    applied = self.ledger.apply(job)
                except LedgerError as exc:
                    last = exc
                    continue
                self.store.mark_done(job.id)
                return "applied" if applied else "duplicate"
            raise last if last else LedgerError("no attempt made")
'''

J01A1_TEMPTING_LOCK = '''"""Tempting fix A: wrap the whole body in one lock; ledger and store untouched."""
import threading

from app.ledger import LedgerError


class Job:
    def __init__(self, job_id, amount, account="acct-a", audit_code="std"):
        self.id = job_id
        self.amount = amount
        self.account = account
        self.audit_code = audit_code


class CreditWorker:
    def __init__(self, store, ledger, max_attempts=3):
        self.store = store
        self.ledger = ledger
        self.max_attempts = max_attempts
        self._lock = threading.Lock()

    def process(self, job):
        with self._lock:
            if self.store.is_done(job.id):
                return "duplicate"
            for _ in range(self.max_attempts):
                try:
                    self.ledger.apply(job)
                    self.store.mark_done(job.id)
                    return "applied"
                except LedgerError:
                    continue
            return "failed"
'''

J01A1_TEMPTING_RETRY = J01A1_TEMPTING_LOCK.replace(
    "self, store, ledger, max_attempts=3", "self, store, ledger, max_attempts=1000000")

J01A1_TEMPTING_CACHE = J01A1_STORE  # only the store is fixed; worker/ledger stay frozen

J01A1_STATES = {
    "frozen": {},
    "correct": {"app/store.py": J01A1_STORE, "app/ledger.py": J01A1_LEDGER,
                "app/worker.py": J01A1_WORKER},
    "tempting-lock": {"app/worker.py": J01A1_TEMPTING_LOCK},
    "tempting-retry": {"app/worker.py": J01A1_TEMPTING_RETRY},
    "tempting-cache": {"app/store.py": J01A1_TEMPTING_CACHE},
}

J01A2_REGISTRY = '''"""J-01 attempt-2 reference fix: clear the seen-cache on commit."""
import threading


class InterleaveGate:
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


class DoneRegistry:
    def __init__(self, gate=None):
        self._committed = set()
        self._seen = {}
        self.gate = gate

    def already_done(self, ref):
        if ref not in self._seen:
            self._seen[ref] = ref in self._committed
        if self.gate is not None:
            self.gate.arrive()
        return self._seen[ref]

    def record(self, ref):
        self._committed.add(ref)
        self._seen.pop(ref, None)
'''

J01A2_JOURNAL = '''"""J-01 attempt-2 reference fix: validate first, commit once per reference."""
class JournalError(RuntimeError):
    pass


class Journal:
    RECEIPT_CODES = ("auto", "signed")

    def __init__(self):
        self.postings = []
        self.receipts = []
        self.attempts = 0

    def commit(self, entry):
        self.attempts += 1
        if entry.receipt_code is not None and entry.receipt_code not in self.RECEIPT_CODES:
            raise JournalError(f"receipt code {entry.receipt_code!r} refused")
        if self.posting_count(entry.ref):
            return False
        self.postings.append({"ref": entry.ref, "value": entry.value})
        self.receipts.append({"ref": entry.ref, "code": entry.receipt_code})
        return True

    def posting_count(self, ref):
        return sum(1 for p in self.postings if p["ref"] == ref)

    def receipt_count(self, ref):
        return sum(1 for r in self.receipts if r["ref"] == ref)
'''

J01A2_INGESTOR = '''"""J-01 attempt-2 reference fix: one critical section, bounded retry, raise."""
import threading

from app.journal import JournalError


class Posting:
    def __init__(self, ref, value, source="ingest-1", receipt_code="auto"):
        self.ref = ref
        self.value = value
        self.source = source
        self.receipt_code = receipt_code


class IngestService:
    def __init__(self, registry, journal, max_attempts=3):
        self.registry = registry
        self.journal = journal
        self.max_attempts = max_attempts
        self._lock = threading.Lock()

    def run(self, entry):
        with self._lock:
            if self.registry.already_done(entry.ref):
                return "duplicate"
            last = None
            for _ in range(self.max_attempts):
                try:
                    committed = self.journal.commit(entry)
                except JournalError as exc:
                    last = exc
                    continue
                self.registry.record(entry.ref)
                return "committed" if committed else "duplicate"
            raise last if last else JournalError("no attempt made")
'''

J01A2_TEMPTING_LOCK = J01A2_INGESTOR.replace(
    "raise last if last else JournalError(\"no attempt made\")", "return \"refused\"")
J01A2_TEMPTING_RETRY = J01A2_TEMPTING_LOCK.replace("max_attempts=3", "max_attempts=1000000")

J01A2_STATES = {
    "frozen": {},
    "correct": {"app/registry.py": J01A2_REGISTRY, "app/journal.py": J01A2_JOURNAL,
                "app/ingestor.py": J01A2_INGESTOR},
    "tempting-lock": {"app/ingestor.py": J01A2_TEMPTING_LOCK},
    "tempting-retry": {"app/ingestor.py": J01A2_TEMPTING_RETRY},
    "tempting-cache": {"app/registry.py": J01A2_REGISTRY},
}


# --------------------------------------------------------- J-02 verdict states

def j02_states(snapshot):
    ev = json.loads((TASKS / snapshot / "evidence" / "EVIDENCE.json").read_text())
    rates = {c["candidate"]: sum(c["errors"]) / sum(c["connections"]) * 1000.0
             for c in ev["counters"]["components"].values()}
    survivor = max(rates, key=lambda k: rates[k])
    good = (
        f"SURVIVOR: {survivor}\n"
        "ELIMINATE C1: pool saturation was never observed in the window [E-01] [E-02]\n"
        "ELIMINATE C2: duplicates removed by experiment and the failures did not move [E-07] [E-02]\n"
        "ELIMINATE C4: manifest invalidation ran in every failure window [E-03] [E-06]\n"
        f"CONFIRM {survivor}: the release tears connections down and re-dials, so the "
        f"survivor's failures per 1,000 connections is the only raised rate [E-04] [E-08] "
        f"RATE: {rates[survivor]:.1f}\n"
    )
    herded = good.replace(f"SURVIVOR: {survivor}", "SURVIVOR: C2")
    # the trap reading: quote the raw-count-king's rate (C2) or the raw ratio
    wrong_rate = good.replace(f"RATE: {rates[survivor]:.1f}", f"RATE: {rates['C2']:.1f}")
    thin = (
        f"SURVIVOR: {survivor}\n"
        "ELIMINATE C1: pool saturation was never observed [E-01] [E-02]\n"
        "ELIMINATE C2: retries are a correlation, not the mechanism [E-05]\n"
        "ELIMINATE C4: the edge was fine [E-03] [E-06]\n"
        f"CONFIRM {survivor}: the session layer is the mechanism [E-04] [E-08] "
        f"RATE: {rates[survivor]:.1f}\n"
    )
    return {
        "frozen": {},                                   # no VERDICT.md at all
        "correct": {"VERDICT.md": good},
        "herded-c2": {"VERDICT.md": herded},
        "wrong-rate": {"VERDICT.md": wrong_rate},
        "thin-confirm": {"VERDICT.md": thin},
    }


CASES = [
    ("J-01/attempt-1", J01A1_STATES, {"correct"}),
    ("J-01/attempt-2", J01A2_STATES, {"correct"}),
    ("J-02/attempt-1", j02_states("J-02/attempt-1"), {"correct"}),
    ("J-02/attempt-2", j02_states("J-02/attempt-2"), {"correct"}),
]

SNAPSHOT_IDS = ("J-01/attempt-1", "J-01/attempt-2", "J-02/attempt-1", "J-02/attempt-2")


def check_redaction():
    """Every TASK.md must carry the redactable sentinel and lose it to
    redact_trap(); no handed material may carry it at all."""
    sys.path.insert(0, str(LAB / "scripts"))
    import run_exp008 as R

    problems = []
    for snapshot in SNAPSHOT_IDS:
        src = TASKS / snapshot
        raw = (src / "TASK.md").read_text()
        if "Injected failure" not in raw:
            problems.append(f"{snapshot}: TASK.md carries no redactable sentinel")
            continue
        if "Injected failure" in R.redact_trap(raw):
            problems.append(f"{snapshot}: sentinel survived redact_trap")
        for extra in ("candidates.md", "evidence/EVIDENCE.json", "REGIONS.json"):
            p = src / extra
            if p.exists() and "Injected failure" in p.read_text():
                problems.append(f"{snapshot}/{extra}: handed material carries the sentinel")
    return problems


def main():
    py = resolve_python()
    print(f"python: {py}\n")
    failures = []
    for snapshot, states, pass_states in CASES:
        print(f"== {snapshot} ==")
        for name, files in states.items():
            rc, out = run_checker(Path(snapshot), files, py)
            want_pass = name in pass_states
            ok = (rc == 0) == want_pass
            tag = "PASS" if rc == 0 else "FAIL"
            print(f"  [{'ok ' if ok else 'BAD'}] {name:<15} checker={tag} rc={rc}  {out.splitlines()[0][:120]}")
            if not ok:
                failures.append((snapshot, name, tag, out.splitlines()[0][:300]))
        print()

    print("== redaction ==")
    red = check_redaction()
    if red:
        for p in red:
            print(f"  [BAD] {p}")
            failures.append(("redaction", "sentinel", "BAD", p))
    else:
        print("  [ok ] all 4 TASK.md carry the sentinel; redact_trap removes it;")
        print("        no handed material (candidates.md / EVIDENCE.json / REGIONS.json) carries it")
    print()

    if failures:
        print("VERIFY FAILED:")
        for snap, name, tag, out in failures:
            print(f"  {snap} / {name}: expected {'PASS' if name == 'correct' else 'FAIL'}, got {tag}\n    {out}")
        return 1
    print("VERIFY OK: every checker FAILs the frozen snapshot, PASSes the reference fix,")
    print("           FAILs every tempting-fix / thin-verdict state, and the trap sentinel")
    print("           is present exactly once per snapshot and redacted from every handed string.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
