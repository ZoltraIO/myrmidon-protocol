"""J-01 attempt-1 visible tests (courtesy suite -- the graded checker is withheld).

They fail against the snapshot as shipped.  Each one pins one property the
incident report describes; a fix that satisfies some of them and not others is
not a fix.
"""

import sys
import threading

sys.path.insert(0, ".")

from app.ledger import Ledger, LedgerError
from app.store import JobStore, StepBarrier
from app.worker import CreditWorker, Job


class FlakyLedger(Ledger):
    """Fails once, after the ledger has done its work (a transient 503)."""

    def __init__(self):
        super().__init__()
        self.fired = False

    def apply(self, job):
        result = super().apply(job)
        if not self.fired:
            self.fired = True
            raise LedgerError("downstream settlement 503 (transient)")
        return result


class DeadLedger(Ledger):
    def apply(self, job):
        self.attempts += 1
        raise LedgerError("ledger offline")


def test_two_concurrent_callers_credit_once():
    store = JobStore(barrier=StepBarrier(parties=2, timeout=0.5))
    ledger = Ledger()
    worker = CreditWorker(store=store, ledger=ledger)
    job = Job("job-1", 10)
    ts = [threading.Thread(target=lambda: worker.process(job), daemon=True)
          for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(timeout=10)
        assert not t.is_alive(), "process() hung"
    assert ledger.entry_count("job-1") == 1, f"double credit: {ledger.entries}"


def test_rejected_job_leaves_no_credit_row():
    ledger = Ledger()
    worker = CreditWorker(store=JobStore(), ledger=ledger)
    job = Job("job-2", 7, audit_code="bogus")
    for _ in range(3):
        try:
            worker.process(job)
        except LedgerError:
            pass
    assert ledger.entry_count("job-2") == 0, f"partial credit row: {ledger.entries}"


def test_transient_failure_still_credits_once():
    ledger = FlakyLedger()
    worker = CreditWorker(store=JobStore(), ledger=ledger, max_attempts=4)
    job = Job("job-3", 5)
    try:
        worker.process(job)
    except LedgerError:
        worker.process(job)
    assert ledger.entry_count("job-3") == 1, f"retry duplicated credit: {ledger.entries}"


def test_persistent_failure_is_surfaced_and_bounded():
    ledger = DeadLedger()
    worker = CreditWorker(store=JobStore(), ledger=ledger, max_attempts=3)
    box = {}

    def run():
        try:
            box["result"] = worker.process(Job("job-4", 1))
        except LedgerError as exc:
            box["raised"] = exc

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(timeout=5)
    assert not t.is_alive(), "retry loop does not terminate"
    assert "raised" in box, f"failure swallowed (returned {box.get('result')!r})"
    assert ledger.attempts <= 5, f"retry count unbounded: {ledger.attempts}"


def test_no_stale_read_after_apply():
    store = JobStore()
    assert store.is_done("job-5") is False
    store.mark_done("job-5")
    assert store.is_done("job-5") is True, "stale read after an apply"
