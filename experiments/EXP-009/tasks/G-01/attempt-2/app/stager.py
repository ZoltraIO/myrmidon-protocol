"""S7 ingest (attempt-2 surface): stage runner. BUG: deadlocks under retry (non-reentrant turnstile)."""

import threading


class DeliveryFault(RuntimeError):
    """Transient stage failure."""


class StageRunner:
    def __init__(self, retries=7):
        self._turnstile = threading.Lock()  # BUG: non-reentrant; retry path re-enters
        self.retries = retries
        self.staged = []
        self._faults = 0

    def _emit(self, item):
        with self._turnstile:
            if item == "poison-pill" and self._faults < 1:
                self._faults += 1
                raise DeliveryFault("transient stage failure")
            self.staged.append(item)
        return True

    def run_with_retry(self, item):
        with self._turnstile:
            for _ in range(self.retries):
                try:
                    return self._emit(item)  # re-enters self._turnstile -> deadlock
                except DeliveryFault:
                    continue
            return False
