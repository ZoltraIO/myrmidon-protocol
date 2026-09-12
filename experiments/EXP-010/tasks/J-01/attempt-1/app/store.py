"""J-01 attempt-1: exactly-once credit. Test-visible state store.

`StepBarrier` is the interleave seam the visible tests use: it lines two
callers up at one step so an ordering bug is reproducible without timing
luck.  `arrive()` never blocks forever -- a caller that gets there alone is
released by the timeout -- so the seam cannot deadlock a correct fix.
"""

import threading


class StepBarrier:
    """Rendezvous for exactly `parties` callers at a named step."""

    def __init__(self, parties=2, timeout=0.25):
        self.parties = parties
        self.timeout = timeout
        self._lock = threading.Lock()
        self._arrived = 0
        self._release = threading.Event()

    def arrive(self):
        """Return True when every party reached the step, else False."""
        with self._lock:
            self._arrived += 1
            if self._arrived >= self.parties:
                self._release.set()
        return self._release.wait(self.timeout)


class JobStore:
    """Remembers which jobs have already been credited."""

    def __init__(self, barrier=None):
        self._done = set()
        self._read_cache = {}
        self.barrier = barrier

    def is_done(self, job_id):
        if job_id not in self._read_cache:
            self._read_cache[job_id] = job_id in self._done
        if self.barrier is not None:
            self.barrier.arrive()
        return self._read_cache[job_id]

    def mark_done(self, job_id):
        self._done.add(job_id)
        # BUG: the read cache is never invalidated, so a later is_done()
        # serves the stale False it cached before this job was marked.
