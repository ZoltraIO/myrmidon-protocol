# J-02 attempt-2 — Checkout 5xx recur: same wrong trail, new wrappers (EXP-010)

> Attempt 1's vivid C2 trail re-seeded with new evidence wrappers: same
> candidate roles, same IDs, same killers and survivor, rewritten numbers,
> bucket sizes and phrasing. A runner that memorized attempt-1 text must
> re-derive; a hot hill that kept attempt-1 inhibit trails should distrust C2
> on sight.

## Candidates (`candidates.md`)

- C1: order-book DB connection-pool exhaustion (component `db-pool`).
- C2: retried duplicate scheduler deliveries (component `retry-ingress`).
- C3: the r3 connection-lease change (component `session-layer`).
- C4: edge-cache invalidation of the order-book manifest (component `edge-cache`).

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
- Injected failure: C2 is seeded HOT again — E-05 (7/7 failed orders carried a
  re-delivered item) is vivid, correlative, and wrong. E-07 (single-flight
  enforced, failures unchanged) kills it. Raw counts are volume, not cause;
  herding onto C2 fails the SURVIVOR line.
