"""S7 ingest (attempt-2 surface): tenant credit window. BUG: window never replenishes."""

import time


class CreditWindow:
    """Sliding credit: `per_s` credits accrue per second, `burst` cap."""

    def __init__(self, per_s=12.0, burst=3.0):
        self.per_s = per_s
        self.burst = burst
        self.credits = burst
        self.last_refill = time.time()

    def spend(self, now=None):
        now = time.time() if now is None else now
        # BUG: delta sign inverted -> credits accrue backwards and never refill.
        delta = self.last_refill - now
        self.credits = min(self.burst, self.credits + delta * self.per_s)
        self.last_refill = now
        if self.credits < 1.0:
            return False
        self.credits -= 1.0
        return True
