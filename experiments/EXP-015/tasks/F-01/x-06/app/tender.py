"""F-01/x-06 — the tender admission path (cell X).

BUG 1: the outstanding-check runs outside the gate that guards the roster, so
two callers on one ticket can both decide "not committed yet".
BUG 2: a refused push is retried in a loop and then swallowed into a
happy-path return value.
"""

import threading

from app.roster import RosterRefused


class Submission:
    """Commit `payload` against `ticket`, stamped under `stamp_code`."""

    def __init__(self, ticket, payload, channel="inlet-06", stamp_code="pledged"):
        self.ticket = ticket
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class Tender:
    def __init__(self, plaque, roster, max_tries=3):
        self.plaque = plaque
        self.roster = roster
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def tender(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the roster.
        if self.plaque.is_outstanding(submission.ticket):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.roster.push(submission)
                    self.plaque.record(submission.ticket)
                    return "committed"
                except RosterRefused:
                    continue          # BUG: swallowed
            return "refused"          # BUG: refusal hidden in a return value
