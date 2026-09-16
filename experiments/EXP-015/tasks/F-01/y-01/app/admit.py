"""F-01/y-01 — the admitter admission path (cell Y).

BUG 1: the outstanding-check runs outside the gate that guards the stack, so
two callers on one ticket can both decide "not committed yet".

The refusal classes are split: CommitStackBusy is retryable, CommitStackRefused is not,
and the retry path recognises only the former.
"""

import threading

from app.stack import CommitStackBusy, CommitStackRefused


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
                except CommitStackBusy:
                    continue
                except CommitStackRefused as exc:
                    raise
