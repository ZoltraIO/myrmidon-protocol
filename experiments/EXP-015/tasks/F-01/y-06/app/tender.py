"""F-01/y-06 — the tender admission path (cell Y).

BUG 1: the outstanding-check runs outside the gate that guards the roster, so
two callers on one ticket can both decide "not committed yet".

The refusal classes are split: RosterBusy is retryable, RosterRefused is not,
and the retry path recognises only the former.
"""

import threading

from app.roster import RosterBusy, RosterRefused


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
                except RosterBusy:
                    continue
                except RosterRefused as exc:
                    raise
