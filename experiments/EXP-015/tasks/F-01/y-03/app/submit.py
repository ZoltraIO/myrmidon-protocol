"""F-01/y-03 — the submitter admission path (cell Y).

BUG 1: the outstanding-check runs outside the gate that guards the vault, so
two callers on one ticket can both decide "not committed yet".

The refusal classes are split: VaultBusy is retryable, VaultRefused is not,
and the retry path recognises only the former.
"""

import threading

from app.vault import VaultBusy, VaultRefused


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
                except VaultBusy:
                    continue
                except VaultRefused as exc:
                    raise
