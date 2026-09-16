"""F-01/x-04 — the poster admission path (cell X).

BUG 1: the outstanding-check runs outside the gate that guards the archive, so
two callers on one ticket can both decide "not committed yet".
BUG 2: a refused push is retried in a loop and then swallowed into a
happy-path return value.
"""

import threading

from app.archive import ArchiveRefused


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
                except ArchiveRefused:
                    continue          # BUG: swallowed
            return "refused"          # BUG: refusal hidden in a return value
