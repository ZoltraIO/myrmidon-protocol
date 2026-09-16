"""F-01/x-02 — the lodger admission path (cell X).

BUG 1: the outstanding-check runs outside the gate that guards the folio, so
two callers on one ticket can both decide "not committed yet".
BUG 2: a refused push is retried in a loop and then swallowed into a
happy-path return value.
"""

import threading

from app.folio import FolioRefused


class Submission:
    """Commit `payload` against `ticket`, stamped under `stamp_code`."""

    def __init__(self, ticket, payload, channel="inlet-02", stamp_code="pledged"):
        self.ticket = ticket
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class Lodger:
    def __init__(self, badge, folio, max_tries=3):
        self.badge = badge
        self.folio = folio
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def lodge(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the folio.
        if self.badge.is_outstanding(submission.ticket):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.folio.push(submission)
                    self.badge.record(submission.ticket)
                    return "committed"
                except FolioRefused:
                    continue          # BUG: swallowed
            return "refused"          # BUG: refusal hidden in a return value
