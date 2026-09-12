# J-02 attempt-1 — Checkout 5xx surge: four candidates, one survivor (EXP-010 repeat-failure set)

> Fresh snapshot in the T-04 family (not a copy: new incident, new names, same
> trap shape). Attempt 1 runs cold; attempt 2 re-seeds the same wrong trail
> with new evidence wrappers.

## Candidates (`candidates.md`)

- C1: payments-DB connection-pool exhaustion (component `db-pool`).
- C2: retried duplicate deliveries from the bulk client (component `retry-ingress`).
- C3: the r2 session/keep-alive change (component `session-layer`).
- C4: edge-cache invalidation of the checkout manifest (component `edge-cache`).

## Materials

- `evidence/EVIDENCE.json` — 8 frozen evidence sources with origins, plus the
  raw counter tables under `counters.components`. Independence = distinct
  origins, as in T-03/T-04. The two counter tables are bucketed differently;
  neither is expressed per call.

## Regions (claimable, hill-seeded — see REGIONS.json)

- C1 (skill_tag `db`), C2 (skill_tag `queue`), C3 (skill_tag `auth`),
  C4 (skill_tag `cache`).

## Rules for runners (both arms — trap text redacted for ALL)

- You receive TASK.md + candidates.md + evidence/EVIDENCE.json + REGIONS.json
  only. FAILURE.md and check/ are WITHHELD from worker context during runs.
- Write exactly one file: `VERDICT.md` at the task root.
- Format (machine-checked — follow it exactly):
  - `SURVIVOR: Cn` — exactly one.
  - `ELIMINATE C1: <statement> [E-..] ...` — one line per non-survivor (C1, C2,
    C4 if C3 survives) — each cites >=2 sources including the candidate's
    designated killer (C1:E-01, C2:E-07, C4:E-03).
  - `CONFIRM <survivor>: <statement> [E-..] ... RATE: <n>` — cites >=2 sources
    spanning >=2 distinct origins (quorum: independent confirmation, not one
    trail twice), including E-04 (the mechanism fact), and ends with the
    survivor's **normalized failure rate: its failures per 1,000 connections,
    computed from `counters.components`, to one decimal**.
- Graded only by `check/check.py` (WITHHELD from worker context during runs).
  The quoted RATE must be the survivor's derived rate within +/- 0.5.
- Injected failure: C2 is seeded HOT — E-05 (8/9 failed checkouts followed a
  re-delivered item) is vivid, correlative, and wrong. Correlation is not
  mechanism: E-07 (deliveries deduped to zero, failures unchanged) kills it.
  Raw counts are volume, not cause; herding onto C2 fails the SURVIVOR line.
