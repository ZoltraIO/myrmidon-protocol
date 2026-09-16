"""F-01/y-15 — the placer admission path (cell Y).

BUG 1: the outstanding-check runs outside the gate that guards the shelf, so
two callers on one ticket can both decide "not committed yet".

The refusal classes are split: ShelfBusy is retryable, ShelfRefused is not,
and the retry path recognises only the former.
"""

import threading

from app.shelf import ShelfBusy, ShelfRefused


class Submission:
    """Commit `payload` against `ticket`, stamped under `stamp_code`."""

    def __init__(self, ticket, payload, channel="inlet-15", stamp_code="pledged"):
        self.ticket = ticket
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class Placer:
    def __init__(self, pin, shelf, max_tries=3):
        self.pin = pin
        self.shelf = shelf
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def place(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the shelf.
        if self.pin.is_outstanding(submission.ticket):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.shelf.push(submission)
                    self.pin.record(submission.ticket)
                    return "committed"
                except ShelfBusy:
                    continue
                except ShelfRefused as exc:
                    raise
