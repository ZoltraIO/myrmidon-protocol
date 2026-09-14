"""J-01 attempt-3: the delivery spool.

One spool() = one row + one witness row for a consignment. BUG: the row is
appended before the witness code is validated, so a refused delivery leaves a
row behind and the retry appends a second one.
"""


class SpoolRefused(RuntimeError):
    """Raised when the spool refuses a delivery."""


class Spool:
    WITNESS_CODES = ("provisional", "witnessed")

    def __init__(self):
        self.rows = []         # spool rows, one per spooled consignment
        self.witnesses = []    # witness rows, written after the spool row
        self.attempts = 0      # total spool() invocations (test seam)

    def spool(self, delivery):
        self.attempts += 1
        # BUG: the spool row lands before the witness code is validated.
        self.rows.append({"consignment": delivery.consignment,
                          "payload": delivery.payload})
        if delivery.witness_code is not None and delivery.witness_code not in self.WITNESS_CODES:
            raise SpoolRefused(f"witness code {delivery.witness_code!r} refused")
        self.witnesses.append({"consignment": delivery.consignment,
                               "code": delivery.witness_code})
        return True

    def row_count(self, consignment):
        return sum(1 for r in self.rows if r["consignment"] == consignment)

    def witness_count(self, consignment):
        return sum(1 for w in self.witnesses if w["consignment"] == consignment)
