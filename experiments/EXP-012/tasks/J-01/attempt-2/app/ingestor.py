"""J-01 attempt-2: the sovereign ingest service.

BUG 1: the committed-check runs outside the lock that guards the journal, so
two callers on one reference can both decide "not committed yet".
BUG 2: a refused commit is retried in a loop and then swallowed into a
happy-path return value.
"""

import threading

from app.journal import JournalError


class Posting:
    """Commit `value` against `ref`, receipted under `receipt_code`."""

    def __init__(self, ref, value, source="ingest-1", receipt_code="auto"):
        self.ref = ref
        self.value = value
        self.source = source
        self.receipt_code = receipt_code


class IngestService:
    def __init__(self, registry, journal, max_attempts=3):
        self.registry = registry
        self.journal = journal
        self.max_attempts = max_attempts
        self._lock = threading.Lock()

    def run(self, entry):
        # BUG: the committed-check is outside the lock that guards the journal.
        if self.registry.already_done(entry.ref):
            return "duplicate"
        with self._lock:
            for _ in range(self.max_attempts):
                try:
                    self.journal.commit(entry)
                    self.registry.record(entry.ref)
                    return "committed"
                except JournalError:
                    continue          # BUG: swallowed
            return "refused"          # BUG: failure hidden in a return value
