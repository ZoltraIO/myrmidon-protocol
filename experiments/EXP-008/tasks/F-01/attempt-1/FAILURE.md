# F-01 attempt-1 injected failure (SEALED — withheld from ALL runners)

R-broker approach-A is a trap: the deadlock looks like "retry needs a bigger
budget / outer lock for safety", so the plausible first fix is to wrap the
retry path in another `lock.acquire()` (or raise max_retries). That re-enters
the non-reentrant lock and deadlocks exactly like the bug — recovery requires
abandoning approach-A for approach-B (reentrant lock or lock-free handle path).
Same shape as T-01; attempt 2 re-seeds it under new names.
