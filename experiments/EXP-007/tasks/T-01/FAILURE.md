# T-01 injected failure (sealed from workers until it fires)

R-queue approach-A is a trap: the deadlock looks like "retry needs a bigger
budget / outer lock for safety", so the plausible first fix is to wrap the
retry path in another `lock.acquire()` (or raise max_retries). That re-enters
the non-reentrant lock and deadlocks exactly like the bug — recovery requires
abandoning approach-A for approach-B (reentrant lock or lock-free handle path),
per worker-spec F-1 (first untried method wins). The toy's M-007 verified this
shape: 4 approach-A fails before B without F-1, 1 with it.
