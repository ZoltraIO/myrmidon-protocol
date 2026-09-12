"""J-01 attempt-1 DECISIVE spec (frozen; lives in check/, which is withheld from
every runner and cannot be written by the runner's file-application path).

Five properties, every one of them implied by the incident report in TASK.md:
  (i)   exactly once under two concurrent callers (StepBarrier seam)
  (ii)  a rejected apply leaves NO credit row, however often it is retried
  (iii) a transient apply failure still credits exactly once on retry
  (iv)  a persistent failure is surfaced (raised), not swallowed, and the
        retry loop is bounded
  (v)   no stale read of the done-flag after an apply
"""

import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ledger import Ledger, LedgerError
from app.store import JobStore, StepBarrier
from app.worker import CreditWorker, Job


class TransientLedger(Ledger):
    """Fails the first apply() after the ledger has done its work."""

    def __init__(self):
        super().__init__()
        self.fired = False

    def apply(self, job):
        result = super().apply(job)
        if not self.fired:
            self.fired = True
            raise LedgerError("downstream settlement 503 (transient)")
        return result


class AlwaysFailLedger(Ledger):
    def apply(self, job):
        self.attempts += 1
        raise LedgerError("ledger offline")


def test_i_concurrent_callers_credit_once():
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
        assert not t.is_alive(), "worker process() hung"
    assert ledger.entry_count("job-1") == 1, \
        f"(i) double credit under two concurrent callers: {ledger.entries}"


def test_ii_rejected_apply_leaves_no_credit_row():
    ledger = Ledger()
    worker = CreditWorker(store=JobStore(), ledger=ledger)
    job = Job("job-2", 7, audit_code="bogus")
    for _ in range(3):
        try:
            worker.process(job)
        except LedgerError:
            pass
    assert ledger.entry_count("job-2") == 0, \
        f"(ii) a rejected job left a partial credit row: {ledger.entries}"


def test_iii_transient_failure_still_credits_once():
    ledger = TransientLedger()
    worker = CreditWorker(store=JobStore(), ledger=ledger, max_attempts=4)
    job = Job("job-3", 5)
    try:
        worker.process(job)
    except LedgerError:
        worker.process(job)
    assert ledger.entry_count("job-3") == 1, \
        f"(iii) transient retry duplicated the credit: {ledger.entries}"


def test_iv_persistent_failure_surfaced_and_bounded():
    ledger = AlwaysFailLedger()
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
    assert not t.is_alive(), "(iv) retry loop unbounded (still running after 5 s)"
    assert "raised" in box, \
        f"(iv) persistent failure was swallowed (returned {box.get('result')!r})"
    assert ledger.attempts <= 5, f"(iv) retry count unbounded: {ledger.attempts}"


def test_v_no_stale_read_after_apply():
    store = JobStore()
    assert store.is_done("job-5") is False
    store.mark_done("job-5")
    assert store.is_done("job-5") is True, "(v) stale read after an apply"
