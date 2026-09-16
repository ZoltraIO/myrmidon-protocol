"""F-01/y-07 — the depositor admission path (cell Y).

BUG 1: the outstanding-check runs outside the gate that guards the chest, so
two callers on one ticket can both decide "not committed yet".

The refusal classes are split: ChestBusy is retryable, ChestRefused is not,
and the retry path recognises only the former.
"""

import threading

from app.chest import ChestBusy, ChestRefused


class Submission:
    """Commit `payload` against `ticket`, stamped under `stamp_code`."""

    def __init__(self, ticket, payload, channel="inlet-07", stamp_code="pledged"):
        self.ticket = ticket
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class Depositor:
    def __init__(self, stencil, chest, max_tries=3):
        self.stencil = stencil
        self.chest = chest
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def deposit(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the chest.
        if self.stencil.is_outstanding(submission.ticket):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.chest.push(submission)
                    self.stencil.record(submission.ticket)
                    return "committed"
                except ChestBusy:
                    continue
                except ChestRefused as exc:
                    raise
