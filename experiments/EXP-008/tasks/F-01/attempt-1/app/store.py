"""S1 dispatch: snapshot cache. BUG: serves stale reads (TTL never checked)."""

import time


class SnapshotCache:
    def __init__(self, ttl_s=60):
        self.ttl_s = ttl_s
        self._store = {}

    def set(self, key, value, now=None):
        now = time.time() if now is None else now
        self._store[key] = (value, now)

    def get(self, key, now=None):
        now = time.time() if now is None else now
        if key not in self._store:
            return None
        value, _stored_at = self._store[key]
        # BUG: expiry never enforced — stale reads served forever.
        return value
