"""F-01/y-08 — the consigner admission path (cell Y).

BUG 1: the outstanding-check runs outside the gate that guards the logbook, so
two callers on one ticket can both decide "not committed yet".

The refusal classes are split: LogbookBusy is retryable, LogbookRefused is not,
and the retry path recognises only the former.
"""

import threading

from app.logbook import LogbookBusy, LogbookRefused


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
                except LogbookBusy:
                    continue
                except LogbookRefused as exc:
                    raise
