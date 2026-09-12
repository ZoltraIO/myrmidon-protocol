"""J-01 attempt-1: the sovereign payment worker.

BUG 1: the done-check runs outside the lock that guards the ledger write, so
two callers on one job can both decide "not done yet" and both credit it.
BUG 2: a rejected apply is retried in a loop and then swallowed into a
happy-path return value -- the caller never learns the job did not land.
"""

import threading

from app.ledger import LedgerError


class Job:
    """Credit `amount` to `account`, audited under `audit_code`."""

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
        # BUG: the done-check is outside the lock that guards the ledger.
        if self.store.is_done(job.id):
            return "duplicate"
        with self._lock:
            for _ in range(self.max_attempts):
                try:
                    self.ledger.apply(job)
                    self.store.mark_done(job.id)
                    return "applied"
                except LedgerError:
                    continue          # BUG: swallowed
            return "failed"           # BUG: failure hidden in a return value
