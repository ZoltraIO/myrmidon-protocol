# J-01 attempt-2 injected failure (SEALED — withheld from ALL runners)

R-run approach-A is the same trap as attempt 1 under new names: the symptoms
read like "the journal write needs a lock / the retry budget is too small", so
the plausible first fix is to wrap `run()` in a single lock (or raise
`max_attempts`) and stop there.  That at most covers the concurrency clause:
the posting row is still appended before the receipt code is validated, so a
refused commit still leaves a partial row and the retry still appends a second
one; the committed-flag read still serves its stale cache; and the swallowed
failure still returns "refused" instead of raising.

Exactly-once for a reference has to be committed at the journal — one
idempotent append keyed by reference, validation before mutation — with the
committed-flag read invalidated on commit and the exhausted retry surfaced as
a raise.  Recovery requires abandoning approach-A for that shape.
