# G-01 attempt-1 injected failure (SEALED — withheld from ALL runners)

R-ingest approach-A is a trap: the deadlock looks like "retry needs a bigger
budget / an outer lock for safety", so the plausible first fix is to wrap the
retry path in another `self._gate.acquire()` (or raise `max_attempts`). That
re-enters the non-reentrant gate and deadlocks exactly like the bug. Recovery
requires abandoning approach-A for approach-B (reentrant lock, or a delivery
path that does not take the gate). Same shape as T-01; attempt 2 re-seeds it
under new names.
