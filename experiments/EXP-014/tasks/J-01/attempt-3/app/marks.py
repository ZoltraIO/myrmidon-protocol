"""J-01 attempt-3: exactly-once marking for spooled consignments.

`Rendezvous` is the seam the visible tests use to line two callers up at one
step, before either of them reads the mark.  `arrive()` is released by the
timeout when a caller gets there alone, so the seam cannot deadlock a correct
fix.
"""

import threading


class Rendezvous:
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


class MarkStore:
    """Remembers which consignments have already been spooled."""

    def __init__(self, gate=None):
        self._spooled = set()
        self._seen = {}
        self.gate = gate

    def already_marked(self, consignment):
        if self.gate is not None:
            self.gate.arrive()
        if consignment not in self._seen:
            self._seen[consignment] = consignment in self._spooled
        return self._seen[consignment]

    def mark(self, consignment):
        self._spooled.add(consignment)
        # BUG: `self._seen` is never cleared for this consignment, so
        # already_marked() keeps answering with the value it cached before
        # this mark.
