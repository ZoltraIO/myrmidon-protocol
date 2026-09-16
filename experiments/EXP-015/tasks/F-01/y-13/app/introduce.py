"""F-01/y-13 — the introducer admission path (cell Y).

BUG 1: the outstanding-check runs outside the gate that guards the drum, so
two callers on one ticket can both decide "not committed yet".

The refusal classes are split: DrumBusy is retryable, DrumRefused is not,
and the retry path recognises only the former.
"""

import threading

from app.drum import DrumBusy, DrumRefused


class Submission:
    """Commit `payload` against `ticket`, stamped under `stamp_code`."""

    def __init__(self, ticket, payload, channel="inlet-13", stamp_code="pledged"):
        self.ticket = ticket
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class Introducer:
    def __init__(self, card, drum, max_tries=3):
        self.card = card
        self.drum = drum
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def introduce(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the drum.
        if self.card.is_outstanding(submission.ticket):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.drum.push(submission)
                    self.card.record(submission.ticket)
                    return "committed"
                except DrumBusy:
                    continue
                except DrumRefused as exc:
                    raise
