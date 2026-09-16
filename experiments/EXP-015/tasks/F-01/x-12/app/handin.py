"""F-01/x-12 — the handin admission path (cell X).

BUG 1: the outstanding-check runs outside the gate that guards the binder, so
two callers on one ticket can both decide "not committed yet".
BUG 2: a refused push is retried in a loop and then swallowed into a
happy-path return value.
"""

import threading

from app.binder import BinderRefused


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
                except BinderRefused:
                    continue          # BUG: swallowed
            return "refused"          # BUG: refusal hidden in a return value
