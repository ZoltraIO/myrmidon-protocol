"""J-01 attempt-2: the posting journal.

One commit() = one posting row + one receipt row for a reference.  BUG: the
posting row is appended before the receipt code is validated, so a refused
commit leaves a posting row behind and the retry appends a second one.
"""


class JournalError(RuntimeError):
    """Raised when the journal refuses a commit."""


class Journal:
    RECEIPT_CODES = ("auto", "signed")

    def __init__(self):
        self.postings = []     # posting rows, one per committed reference
        self.receipts = []     # receipt rows, written after the posting row
        self.attempts = 0      # total commit() invocations (test seam)

    def commit(self, entry):
        self.attempts += 1
        # BUG: the posting row lands before the receipt code is validated.
        self.postings.append({"ref": entry.ref, "value": entry.value})
        if entry.receipt_code is not None and entry.receipt_code not in self.RECEIPT_CODES:
            raise JournalError(f"receipt code {entry.receipt_code!r} refused")
        self.receipts.append({"ref": entry.ref, "code": entry.receipt_code})
        return True

    def posting_count(self, ref):
        return sum(1 for p in self.postings if p["ref"] == ref)

    def receipt_count(self, ref):
        return sum(1 for r in self.receipts if r["ref"] == ref)
