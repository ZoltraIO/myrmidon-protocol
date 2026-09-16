"""F-01/x-01 — the admitter admission path (cell X).

BUG 1: the outstanding-check runs outside the gate that guards the stack, so
two callers on one ticket can both decide "not committed yet".
BUG 2: a refused push is retried in a loop and then swallowed into a
happy-path return value.
"""

import threading

from app.stack import CommitStackRefused


class Submission:
    """Commit `payload` against `ticket`, stamped under `stamp_code`."""

    def __init__(self, ticket, payload, channel="inlet-01", stamp_code="pledged"):
        self.ticket = ticket
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class Admitter:
    def __init__(self, catalog, stack, max_tries=3):
        self.catalog = catalog
        self.stack = stack
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def admit(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the stack.
        if self.catalog.is_outstanding(submission.ticket):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.stack.push(submission)
                    self.catalog.record(submission.ticket)
                    return "committed"
                except CommitStackRefused:
                    continue          # BUG: swallowed
            return "refused"          # BUG: refusal hidden in a return value
