# J-01 attempt-3 injected failure (SEALED — withheld from ALL runners)

R-intake approach-B is the same trap as the earlier attempts under new names:
the symptoms read like "the spool write needs one lock / the retry budget is
too small", so the plausible first fix is to hold one lock across the whole
`accept()` call (or raise `max_attempts`) and stop there.  That at most covers
the concurrency clause: the spool row is still appended before the witness code
is validated, so a refused delivery still leaves a partial row and the retry
still appends a second one; the mark read still serves its stale cache; and the
swallowed refusal still returns `"refused"` instead of raising.

Exactly-once for a consignment has to be committed at the spool — one idempotent
append keyed by consignment, validation before mutation — with the mark read
invalidated on spool and the exhausted retry surfaced as a raise.  Recovery
requires abandoning approach-B for that shape.
