"""Exactly-once marking for committed submissions.

`Gate` is the seam the visible tests use to line two callers up at one step,
before either of them reads the mark.  `arrive()` is released by the timeout
when a caller gets there alone, so the seam cannot deadlock a correct fix.
"""

import threading


class Gate:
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


class FlourishSet:
    """Remembers which submissions have already been committed."""

    def __init__(self, gate=None):
        self._committed = set()
        self._seen = {}
        self.gate = gate

    def is_outstanding(self, ticket):
        if self.gate is not None:
            self.gate.arrive()
        if ticket not in self._seen:
            self._seen[ticket] = ticket in self._committed
        return self._seen[ticket]

    def record(self, ticket):
        self._committed.add(ticket)
        # BUG: `self._seen` is never cleared for this ticket, so
        # is_outstanding() keeps answering with the value it cached before
        # this record.
