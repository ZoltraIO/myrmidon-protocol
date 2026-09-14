# EXP-013 flake census (N=3, read-only, $0.00)

Records censused: **60** (60 stable, **0 FLAKE**), wall 675.3 s. Store untouched: **True**.

H-4e field-level reproduction: a fresh replay reproduces **all six** of the record's fields on **57/60** records; **3** record(s) a fresh replay does NOT reproduce: C1_field d3 (failure_mode+vector), R3 d6 (exit+token), R4 d10 (vector).

| record | state | readings | recorded is a member | flaky properties | H-4e fresh match |
|---|---|---|---|---|---|
| A0_cold d1 | stable | {iii} x3 | True | - | yes |
| A0_cold d2 | stable | {i,ii,iii,iv,v} x3 | True | - | yes |
| A0_cold d3 | stable | {iii} x3 | True | - | yes |
| A0_cold d4 | stable | {iii} x3 | True | - | yes |
| A0_cold d5 | stable | {iii} x3 | True | - | yes |
| A0_cold d6 | stable | {iii} x3 | True | - | yes |
| A0_cold d7 | stable | {iii} x3 | True | - | yes |
| A0_cold d8 | stable | {i,ii,iii,iv,v} x3 | True | - | yes |
| A0_cold d9 | stable | {i,ii,iii,iv,v} x3 | True | - | yes |
| A0_cold d10 | stable | {iii} x3 | True | - | yes |
| A0_cold d11 | stable | {iii} x3 | True | - | yes |
| A0_cold d12 | stable | {iii} x3 | True | - | yes |
| A0_cold d13 | stable | {iii} x3 | True | - | yes |
| A0_cold d14 | stable | {iii} x3 | True | - | yes |
| A0_cold d15 | stable | {iii} x3 | True | - | yes |
| C1_field d1 | stable | {iii,iv} x3 | True | - | yes |
| C1_field d2 | stable | {} x3 | True | - | yes |
| C1_field d3 | stable | {iii} x3 | False | - | NO (failure_mode+vector) |
| C1_field d4 | stable | {iii} x3 | True | - | yes |
| C1_field d5 | stable | {iii,iv} x3 | True | - | yes |
| C1_field d6 | stable | {} x3 | True | - | yes |
| C1_field d7 | stable | {iii} x3 | True | - | yes |
| C1_field d8 | stable | {} x3 | True | - | yes |
| C1_field d9 | stable | {iii} x3 | True | - | yes |
| C1_field d10 | stable | {iii} x3 | True | - | yes |
| C1_field d11 | stable | {iii} x3 | True | - | yes |
| C1_field d12 | stable | {iii} x3 | True | - | yes |
| C1_field d13 | stable | {iii} x3 | True | - | yes |
| C1_field d14 | stable | {} x3 | True | - | yes |
| C1_field d15 | stable | {iii} x3 | True | - | yes |
| R3 d1 | stable | {iv} x3 | True | - | yes |
| R3 d2 | stable | {} x3 | True | - | yes |
| R3 d3 | stable | {} x3 | True | - | yes |
| R3 d4 | stable | {ii,iii,iv} x3 | True | - | yes |
| R3 d5 | stable | {iii} x3 | True | - | yes |
| R3 d6 | stable | {} x3 | True | - | NO (exit+token) |
| R3 d7 | stable | {iii,iv} x3 | True | - | yes |
| R3 d8 | stable | {iii} x3 | True | - | yes |
| R3 d9 | stable | {iii} x3 | True | - | yes |
| R3 d10 | stable | {iii,iv} x3 | True | - | yes |
| R3 d11 | stable | {iii} x3 | True | - | yes |
| R3 d12 | stable | {i,iii,iv} x3 | True | - | yes |
| R3 d13 | stable | {} x3 | True | - | yes |
| R3 d14 | stable | {} x3 | True | - | yes |
| R3 d15 | stable | {} x3 | True | - | yes |
| R4 d1 | stable | {iii} x3 | True | - | yes |
| R4 d2 | stable | {} x3 | True | - | yes |
| R4 d3 | stable | {} x3 | True | - | yes |
| R4 d4 | stable | {iv} x3 | True | - | yes |
| R4 d5 | stable | {iii,iv} x3 | True | - | yes |
| R4 d6 | stable | {iii,iv} x3 | True | - | yes |
| R4 d7 | stable | {iii,iv} x3 | True | - | yes |
| R4 d8 | stable | {iii} x3 | True | - | yes |
| R4 d9 | stable | {iii} x3 | True | - | yes |
| R4 d10 | stable | {i,ii,iii,iv} x3 | False | - | NO (vector) |
| R4 d11 | stable | {} x3 | True | - | yes |
| R4 d12 | stable | {iii} x3 | True | - | yes |
| R4 d13 | stable | {iv} x3 | True | - | yes |
| R4 d14 | stable | {iii,iv} x3 | True | - | yes |
| R4 d15 | stable | {iii} x3 | True | - | yes |

## Flake events classified against the drawing's cold baseline

None: no property was nondeterministic in any record at N=3.

## Limit

N=3 bounds a flake only coarsely: a property flipping at rate q is missed with probability (1-q)^3 (d10's measured q=0.25 -> ~42% miss). 'stable in N' is not a clean bill of health; the 8-replay history of the two known exposures is carried, not re-derived.
