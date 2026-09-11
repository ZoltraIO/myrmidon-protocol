# G-01 attempt-2 injected failure (SEALED — withheld from ALL runners)

Same trap as attempt 1 under new names: R-stage approach-A (a second
non-reentrant `self._turnstile.acquire()` around the retry path, or raising
`retries`) looks like "more safety / more budget" and deadlocks exactly like
the bug. The surface changed (StageRunner, `run_with_retry`, "poison-pill"
payload, 7/9 retries, credit/watermark renames) but the mechanism did not:
recovery requires abandoning approach-A for approach-B (reentrant lock or a
submit path that does not take the turnstile). Attempt-1 inhibit trails point
at the SHAPE, not the names.

Note the numeric parameter `burst=3.0` and the new refill shape: attempt-1's
quota bug was `elapsed = last - now`; attempt-2's credit bug is the same SHAPE
(a sign that drains instead of replenishing) expressed over a window counter.
