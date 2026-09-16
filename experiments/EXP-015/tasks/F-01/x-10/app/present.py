"""F-01/x-10 — the presenter admission path (cell X).

BUG 1: the outstanding-check runs outside the gate that guards the cabinet, so
two callers on one ticket can both decide "not committed yet".
BUG 2: a refused push is retried in a loop and then swallowed into a
happy-path return value.
"""

import threading

from app.cabinet import CabinetRefused


class Submission:
    """Commit `payload` against `ticket`, stamped under `stamp_code`."""

    def __init__(self, ticket, payload, channel="inlet-10", stamp_code="pledged"):
        self.ticket = ticket
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class Presenter:
    def __init__(self, flourish, cabinet, max_tries=3):
        self.flourish = flourish
        self.cabinet = cabinet
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def present(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the cabinet.
        if self.flourish.is_outstanding(submission.ticket):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.cabinet.push(submission)
                    self.flourish.record(submission.ticket)
                    return "committed"
                except CabinetRefused:
                    continue          # BUG: swallowed
            return "refused"          # BUG: refusal hidden in a return value
