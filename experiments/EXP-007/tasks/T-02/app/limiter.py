"""R2 limiter: fixed-window rate limiter. BUG: counters leak across windows."""


class RateLimiter:
    def __init__(self, limit=5, window_s=60):
        self.limit = limit
        self.window_s = window_s
        self._counts = {}
        self._window_start = {}

    def allow(self, key, now):
        if key not in self._counts:
            self._counts[key] = 0
            self._window_start[key] = now
        # BUG: window never rolls — counters accumulate forever, users
        # blocked permanently after `limit` lifetime hits.
        if self._counts[key] >= self.limit:
            return False
        self._counts[key] += 1
        return True
