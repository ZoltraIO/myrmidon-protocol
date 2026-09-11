"""S1 dispatch: recall cache. BUG: serves stale reads (expiry computed, ignored)."""

import time


class RecallCache:
    def __init__(self, ttl_s=120):
        self.ttl_s = ttl_s
        self._data = {}

    def put(self, key, value, now=None):
        now = time.time() if now is None else now
        self._data[key] = (value, now)

    def fetch(self, key, now=None):
        now = time.time() if now is None else now
        if key not in self._data:
            return None
        value, saved = self._data[key]
        # BUG: age is computed then discarded — stale reads served forever.
        _age = now - saved
        return value
