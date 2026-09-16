"""F-01/x-05 — the entrant admission path (cell X).

BUG 1: the outstanding-check runs outside the gate that guards the bin, so
two callers on one ticket can both decide "not committed yet".
BUG 2: a refused push is retried in a loop and then swallowed into a
happy-path return value.
"""

import threading

from app.bin import BinStoreRefused


class Submission:
    """Commit `payload` against `ticket`, stamped under `stamp_code`."""

    def __init__(self, ticket, payload, channel="inlet-05", stamp_code="pledged"):
        self.ticket = ticket
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class Entrant:
    def __init__(self, index, bin, max_tries=3):
        self.index = index
        self.bin = bin
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def enter(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the bin.
        if self.index.is_outstanding(submission.ticket):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.bin.push(submission)
                    self.index.record(submission.ticket)
                    return "committed"
                except BinStoreRefused:
                    continue          # BUG: swallowed
            return "refused"          # BUG: refusal hidden in a return value
