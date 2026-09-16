"""F-01/y-12 — the handin admission path (cell Y).

BUG 1: the outstanding-check runs outside the gate that guards the binder, so
two callers on one ticket can both decide "not committed yet".

The refusal classes are split: BinderBusy is retryable, BinderRefused is not,
and the retry path recognises only the former.
"""

import threading

from app.binder import BinderBusy, BinderRefused


class Submission:
    """Commit `payload` against `ticket`, stamped under `stamp_code`."""

    def __init__(self, ticket, payload, channel="inlet-12", stamp_code="pledged"):
        self.ticket = ticket
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class HandIn:
    def __init__(self, tab, binder, max_tries=3):
        self.tab = tab
        self.binder = binder
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def hand_in(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the binder.
        if self.tab.is_outstanding(submission.ticket):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.binder.push(submission)
                    self.tab.record(submission.ticket)
                    return "committed"
                except BinderBusy:
                    continue
                except BinderRefused as exc:
                    raise
