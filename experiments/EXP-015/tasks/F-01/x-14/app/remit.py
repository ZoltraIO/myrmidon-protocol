"""F-01/x-14 — the remitter admission path (cell X).

BUG 1: the outstanding-check runs outside the gate that guards the pile, so
two callers on one ticket can both decide "not committed yet".
BUG 2: a refused push is retried in a loop and then swallowed into a
happy-path return value.
"""

import threading

from app.pile import PileRefused


class Submission:
    """Commit `payload` against `ticket`, stamped under `stamp_code`."""

    def __init__(self, ticket, payload, channel="inlet-14", stamp_code="pledged"):
        self.ticket = ticket
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class Remitter:
    def __init__(self, stamp, pile, max_tries=3):
        self.stamp = stamp
        self.pile = pile
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def remit(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the pile.
        if self.stamp.is_outstanding(submission.ticket):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.pile.push(submission)
                    self.stamp.record(submission.ticket)
                    return "committed"
                except PileRefused:
                    continue          # BUG: swallowed
            return "refused"          # BUG: refusal hidden in a return value
