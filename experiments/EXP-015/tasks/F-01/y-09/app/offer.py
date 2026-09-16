"""F-01/y-09 — the offeror admission path (cell Y).

BUG 1: the outstanding-check runs outside the gate that guards the rack, so
two callers on one ticket can both decide "not committed yet".

The refusal classes are split: RackBusy is retryable, RackRefused is not,
and the retry path recognises only the former.
"""

import threading

from app.rack import RackBusy, RackRefused


class Submission:
    """Commit `payload` against `ticket`, stamped under `stamp_code`."""

    def __init__(self, ticket, payload, channel="inlet-09", stamp_code="pledged"):
        self.ticket = ticket
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class Offeror:
    def __init__(self, token, rack, max_tries=3):
        self.token = token
        self.rack = rack
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def offer(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the rack.
        if self.token.is_outstanding(submission.ticket):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.rack.push(submission)
                    self.token.record(submission.ticket)
                    return "committed"
                except RackBusy:
                    continue
                except RackRefused as exc:
                    raise
