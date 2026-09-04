"""R1 queue: retry worker. BUG: deadlocks under retry (non-reentrant lock)."""

import threading


class RetryWorker:
    def __init__(self, max_retries=3):
        self.lock = threading.Lock()  # BUG: non-reentrant; retry path re-acquires
        self.max_retries = max_retries
        self.attempts = 0
        self.done = []

    def _handle(self, item):
        with self.lock:
            if item == "boom" and self.attempts < 1:
                self.attempts += 1
                raise RuntimeError("transient failure")
            self.done.append(item)
        return True

    def process_with_retry(self, item):
        with self.lock:
            for _ in range(self.max_retries):
                try:
                    return self._handle(item)  # re-enters self.lock -> deadlock
                except RuntimeError:
                    continue
            return False
