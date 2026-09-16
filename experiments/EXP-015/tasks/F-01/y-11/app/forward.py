"""F-01/y-11 — the forwarder admission path (cell Y).

BUG 1: the outstanding-check runs outside the gate that guards the docket, so
two callers on one ticket can both decide "not committed yet".

The refusal classes are split: DocketBusy is retryable, DocketRefused is not,
and the retry path recognises only the former.
"""

import threading

from app.docket import DocketBusy, DocketRefused


class Submission:
    """Commit `payload` against `ticket`, stamped under `stamp_code`."""

    def __init__(self, ticket, payload, channel="inlet-11", stamp_code="pledged"):
        self.ticket = ticket
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class Forwarder:
    def __init__(self, charter, docket, max_tries=3):
        self.charter = charter
        self.docket = docket
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def forward(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the docket.
        if self.charter.is_outstanding(submission.ticket):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.docket.push(submission)
                    self.charter.record(submission.ticket)
                    return "committed"
                except DocketBusy:
                    continue
                except DocketRefused as exc:
                    raise
