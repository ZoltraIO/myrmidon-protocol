"""J-01 attempt-2: exactly-once posting. Test-visible state registry.

`InterleaveGate` is the seam the visible tests use to line two callers up at
one step.  `arrive()` is released by the timeout when a caller gets there
alone, so the seam cannot deadlock a correct fix.
"""

import threading


class InterleaveGate:
    """Rendezvous for exactly `parties` callers at one step."""

    def __init__(self, parties=2, hold=0.25):
        self.parties = parties
        self.hold = hold
        self._lock = threading.Lock()
        self._waiting = 0
        self._open = threading.Event()

    def arrive(self):
        with self._lock:
            self._waiting += 1
            if self._waiting >= self.parties:
                self._open.set()
        return self._open.wait(self.hold)


class DoneRegistry:
    """Remembers which postings have already been committed."""

    def __init__(self, gate=None):
        self._committed = set()
        self._seen = {}
        self.gate = gate

    def already_done(self, ref):
        if ref not in self._seen:
            self._seen[ref] = ref in self._committed
        if self.gate is not None:
            self.gate.arrive()
        return self._seen[ref]

    def record(self, ref):
        self._committed.add(ref)
        # BUG: `self._seen` is never cleared for this ref, so already_done()
        # keeps answering with the value it cached before this commit.
