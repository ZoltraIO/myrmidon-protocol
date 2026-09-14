# EXP-013 flake census (N=3, read-only, $0.00)

Records censused: **1** (1 stable, **0 FLAKE**), wall 12.8 s. Store untouched: **True**.

H-4e field-level reproduction: a fresh replay reproduces **all six** of the record's fields on **0/1** records; **1** record(s) a fresh replay does NOT reproduce: R4 d10 (vector).

| record | state | readings | recorded is a member | flaky properties | H-4e fresh match |
|---|---|---|---|---|---|
| R4 d10 | stable | {i,ii,iii,iv} x3 | False | - | NO (vector) |

## Flake events classified against the drawing's cold baseline

None: no property was nondeterministic in any record at N=3.

## Limit

N=3 bounds a flake only coarsely: a property flipping at rate q is missed with probability (1-q)^3 (d10's measured q=0.25 -> ~42% miss). 'stable in N' is not a clean bill of health; the 8-replay history of the two known exposures is carried, not re-derived.
