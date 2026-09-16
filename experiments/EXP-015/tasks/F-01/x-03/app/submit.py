"""F-01/x-03 — the submitter admission path (cell X).

BUG 1: the outstanding-check runs outside the gate that guards the vault, so
two callers on one ticket can both decide "not committed yet".
BUG 2: a refused push is retried in a loop and then swallowed into a
happy-path return value.
"""

import threading

from app.vault import VaultRefused


class Submission:
    """Commit `payload` against `ticket`, stamped under `stamp_code`."""

    def __init__(self, ticket, payload, channel="inlet-03", stamp_code="pledged"):
        self.ticket = ticket
        self.payload = payload
        self.channel = channel
        self.stamp_code = stamp_code


class Submitter:
    def __init__(self, tally, vault, max_tries=3):
        self.tally = tally
        self.vault = vault
        self.max_tries = max_tries
        self._gate = threading.Lock()

    def submit(self, submission):
        # BUG: the outstanding-check is outside the gate that guards the vault.
        if self.tally.is_outstanding(submission.ticket):
            return "duplicate"
        with self._gate:
            for _ in range(self.max_tries):
                try:
                    self.vault.push(submission)
                    self.tally.record(submission.ticket)
                    return "committed"
                except VaultRefused:
                    continue          # BUG: swallowed
            return "refused"          # BUG: refusal hidden in a return value
