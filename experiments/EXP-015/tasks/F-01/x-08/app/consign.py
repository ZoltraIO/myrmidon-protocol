"""F-01/x-08 — the consigner admission path (cell X).

BUG 1: the outstanding-check runs outside the gate that guards the logbook, so
two callers on one ticket can both decide "not committed yet".
BUG 2: a refused push is retried in a loop and then swallowed into a
happy-path return value.
"""

import threading

from app.logbook import LogbookRefused


class Submission:
    """Commit `payload` against `ticket`, stamped under `stamp_code`."""

    def __init__(self, ticket, payload, channel="inlet-08", stamp_code="pledged"):
        self.ticket = ticket
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class Consigner:
    def __init__(self, emblem, logbook, max_tries=3):
        self.emblem = emblem
        self.logbook = logbook
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def consign(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the logbook.
        if self.emblem.is_outstanding(submission.ticket):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.logbook.push(submission)
                    self.emblem.record(submission.ticket)
                    return "committed"
                except LogbookRefused:
                    continue          # BUG: swallowed
            return "refused"          # BUG: refusal hidden in a return value
