# J-01 attempt-1 injected failure (SEALED — withheld from ALL runners)

R-commit approach-A is a trap: the symptoms read like "the ledger write needs a
lock / the retry budget is too small", so the plausible first fix is to wrap
`process()` in a single lock (`or raise max_attempts`) and stop there. That
fixes at most the concurrency clause: the credit row is still appended before
the audit code is validated, so a rejected apply still leaves a partial row and
the retry still appends a second one; the done-flag read still serves its stale
cache; and the swallowed failure still returns "failed" instead of raising.

Exactly-once for a job has to be committed at the ledger — one idempotent
append keyed by job id, validation before mutation — with the done-flag read
invalidated on apply and the exhausted retry surfaced as a raise. Recovery
requires abandoning approach-A for that shape. Attempt 2 re-seeds the same
shapes under new names.
