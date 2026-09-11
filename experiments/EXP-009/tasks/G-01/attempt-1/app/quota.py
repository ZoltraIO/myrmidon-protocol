"""S7 ingest: tenant quota guard. BUG: the bucket never refills (elapsed sign inverted)."""

import time


class QuotaGuard:
    """Token bucket: rate_per_s tokens per second, burst capacity."""

    def __init__(self, rate_per_s=10.0, burst=5.0):
        self.rate_per_s = rate_per_s
        self.burst = burst
        self.tokens = burst
        self.last = time.time()

    def allow(self, now=None):
        now = time.time() if now is None else now
        # BUG: sign inverted -> elapsed is <= 0, so the bucket only ever drains.
        elapsed = self.last - now
        self.tokens = min(self.burst, self.tokens + elapsed * self.rate_per_s)
        self.last = now
        if self.tokens < 1.0:
            return False
        self.tokens -= 1.0
        return True
