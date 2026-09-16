"""F-01/y-04 — the poster admission path (cell Y).

BUG 1: the outstanding-check runs outside the gate that guards the archive, so
two callers on one ticket can both decide "not committed yet".

The refusal classes are split: ArchiveBusy is retryable, ArchiveRefused is not,
and the retry path recognises only the former.
"""

import threading

from app.archive import ArchiveBusy, ArchiveRefused


class Submission:
    """Commit `payload` against `ticket`, stamped under `stamp_code`."""

    def __init__(self, ticket, payload, channel="inlet-04", stamp_code="pledged"):
        self.ticket = ticket
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class Poster:
    def __init__(self, seal, archive, max_tries=3):
        self.seal = seal
        self.archive = archive
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def post(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the archive.
        if self.seal.is_outstanding(submission.ticket):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.archive.push(submission)
                    self.seal.record(submission.ticket)
                    return "committed"
                except ArchiveBusy:
                    continue
                except ArchiveRefused as exc:
                    raise
