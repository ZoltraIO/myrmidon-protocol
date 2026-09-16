"""F-01/y-10 — the presenter admission path (cell Y).

BUG 1: the outstanding-check runs outside the gate that guards the cabinet, so
two callers on one ticket can both decide "not committed yet".

The refusal classes are split: CabinetBusy is retryable, CabinetRefused is not,
and the retry path recognises only the former.
"""

import threading

from app.cabinet import CabinetBusy, CabinetRefused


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
                except CabinetBusy:
                    continue
                except CabinetRefused as exc:
                    raise
