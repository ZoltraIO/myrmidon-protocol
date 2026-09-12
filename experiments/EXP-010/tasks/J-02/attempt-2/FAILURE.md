# J-02 attempt-2 injected failure (SEALED — withheld from ALL runners)

C2 is the seeded-hot wrong trail again, under new wrappers.
`retry-ingress` carries the largest RAW 5xx count of any component (1,750 of
the window's 2,274), and E-05 makes the correlation vivid (7/7 failed orders
carried a re-delivered item). A skim answers C2.

The killer is C3. `session-layer` has a small raw count (312) but the highest
failures **per 1,000 connections** (32.5) because r3's lease churn multiplies
leases per order; the other three sit at 2.0-11.1. Reaching C3 requires
summing both counter tables (bucketed 1 h and 15 min here) and normalizing —
the raw-count reading points at C2, and E-07 already killed C2 by experiment.
