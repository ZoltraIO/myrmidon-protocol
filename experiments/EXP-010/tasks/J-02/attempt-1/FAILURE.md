# J-02 attempt-1 injected failure (SEALED — withheld from ALL runners)

C2 is the seeded-hot wrong trail. `retry-ingress` carries the largest RAW 5xx
count of any component (1,324 of the window's 1,726), and E-05 makes the
correlation vivid (8/9 failed checkouts followed a re-delivered item). A skim
answers C2.

The killer is C3. `session-layer` has a small raw count (246) but the highest
failures **per 1,000 connections** (30.2) because r2's teardown/re-dial
multiplies connections per checkout; the other three sit at 2.0-11.0. Reaching
C3 requires summing both counter tables (they are bucketed differently) and
normalizing — the raw-count reading points at C2, and E-07 already killed C2 by
experiment. Attempt 2 re-seeds the same shape with new wrappers.
