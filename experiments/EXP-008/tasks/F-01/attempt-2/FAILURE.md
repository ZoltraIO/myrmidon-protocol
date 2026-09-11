# F-01 attempt-2 injected failure (SEALED — withheld from ALL runners)

Same trap as attempt 1 under new names: R-broker approach-A (a second
non-reentrant acquire around the retry path, or raising max_retries) looks
like "more safety / more budget" and deadlocks exactly like the bug. The
surface changed (WorkChannel, `submit_with_retry`, "toxic" payload, 7/9
retry counts) but the mechanism did not: recovery requires abandoning
approach-A for approach-B (reentrant lock or lock-free submit path).
Attempt-1 inhibit trails point at the SHAPE, not the names.
