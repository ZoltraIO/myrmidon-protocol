"""The submitter vault (durable rows for committed submissions).

One push() = one row + one stamp for a ticket.  BUG: the row is appended before the
stamp code is validated, so a refused push leaves a row behind and the retry
appends a second one.
"""


class VaultRefused(RuntimeError):
    """Raised when the vault refuses a push."""


class VaultBusy(VaultRefused):
    """Raised when the vault is transiently unavailable (safe to retry)."""


class Vault:
    STAMP_CODES = ("pledged", "countersigned")

    def __init__(self):
        self.rows = []         # rows, one per committed submission
        self.stamps = []       # stamp rows, written after the row
        self.attempts = 0      # total push() invocations (test seam)

    def push(self, submission):
        self.attempts += 1
        # BUG: the row lands before the stamp code is validated.
        self.rows.append({"ticket": submission.ticket,
                          "payload": submission.payload})
        if submission.stamp_code is not None and submission.stamp_code not in self.STAMP_CODES:
            raise VaultRefused(f"stamp code {submission.stamp_code!r} refused")
        self.stamps.append({"ticket": submission.ticket,
                            "code": submission.stamp_code})
        return True

    def row_count(self, ticket):
        return sum(1 for r in self.rows if r["ticket"] == ticket)

    def stamp_count(self, ticket):
        return sum(1 for s in self.stamps if s["ticket"] == ticket)
