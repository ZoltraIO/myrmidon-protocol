"""S1 dispatch: work channel. BUG: deadlocks under retry (non-reentrant lock)."""

import threading


class WorkChannel:
    def __init__(self, max_retries=7):
        self.lock = threading.Lock()  # BUG: non-reentrant; retry path re-acquires
        self.max_retries = max_retries
        self.tries = 0
        self.finished = []

    def _submit(self, job):
        with self.lock:
            if job == "toxic" and self.tries < 2:
                self.tries += 1
                raise RuntimeError("backend busy, retry me")
            self.finished.append(job)
        return True

    def submit_with_retry(self, job):
        with self.lock:
            for _ in range(self.max_retries):
                try:
                    return self._submit(job)  # re-enters self.lock -> deadlock
                except RuntimeError:
                    continue
            return False
