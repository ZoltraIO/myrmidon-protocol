"""S7 ingest: worker submission. BUG: deadlocks under retry (non-reentrant gate)."""

import threading


class ToxicJob(RuntimeError):
    """Transient delivery failure."""


class IngestPool:
    def __init__(self, max_attempts=3):
        self._gate = threading.Lock()  # BUG: non-reentrant; retry path re-enters
        self.max_attempts = max_attempts
        self.delivered = []
        self._seen_toxic = 0

    def _deliver(self, item):
        with self._gate:
            if item == "toxic" and self._seen_toxic < 1:
                self._seen_toxic += 1
                raise ToxicJob("transient delivery failure")
            self.delivered.append(item)
        return True

    def submit_with_retry(self, item):
        with self._gate:
            for _ in range(self.max_attempts):
                try:
                    return self._deliver(item)  # re-enters self._gate -> deadlock
                except ToxicJob:
                    continue
            return False
