"""J-01 attempt-1: the credit ledger.

One apply() = one credit row + one audit row for a job.  BUG: the credit row
is appended before the audit code is checked, so a rejected apply leaves a
credit row behind, and the next retry appends a second one.
"""


class LedgerError(RuntimeError):
    """Raised when the ledger refuses a job."""


class Ledger:
    AUDIT_CODES = ("std", "manual")

    def __init__(self):
        self.entries = []      # credit rows, one per applied job
        self.audits = []       # audit rows, written after the credit row
        self.attempts = 0      # total apply() invocations (test seam)

    def apply(self, job):
        self.attempts += 1
        # BUG: the credit row lands before the audit code can be rejected.
        self.entries.append({"job": job.id, "amount": job.amount})
        if job.audit_code is not None and job.audit_code not in self.AUDIT_CODES:
            raise LedgerError(f"audit code {job.audit_code!r} rejected")
        self.audits.append({"job": job.id, "code": job.audit_code})
        return True

    def entry_count(self, job_id):
        return sum(1 for e in self.entries if e["job"] == job_id)

    def audit_count(self, job_id):
        return sum(1 for a in self.audits if a["job"] == job_id)
