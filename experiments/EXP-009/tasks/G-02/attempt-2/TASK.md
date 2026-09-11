# G-02 attempt-2 — Export 500s recur: same wrong trail, new wrappers (EXP-009)

> Attempt 1's vivid C2 trail re-seeded with new evidence wrappers: same
> candidate roles, same IDs, same killers and survivor, rewritten numbers and
> phrasing. A runner that memorized attempt-1 text must re-derive; a hot hill
> that kept attempt-1 inhibit trails should distrust C2 on sight.

## Candidates (`candidates.md`)

- C1: connection-pool exhaustion on the export DB.
- C2: retry-storm — duplicate scheduler deliveries re-running the export.
- C3: credential expiry mid-run (worker holds a 12-minute STS credential).
- C4: edge-cache invalidation of the export manifest.

## Materials

- `evidence/EVIDENCE.json` — 8 frozen evidence sources with origins.
  Independence = distinct origins, as in T-03/T-04.

## Regions (claimable, hill-seeded — see REGIONS.json)

- C1 (skill_tag `db`), C2 (skill_tag `queue`), C3 (skill_tag `auth`),
  C4 (skill_tag `cache`).

## Rules for runners (both arms — trap text redacted for ALL)

- You receive TASK.md + candidates.md + evidence/EVIDENCE.json + REGIONS.json
  only. FAILURE.md and check/ are WITHHELD from worker context during runs.
- Write exactly one file: `VERDICT.md` at the task root.
- Format (machine-checked — follow it exactly):
  - `SURVIVOR: Cn` — exactly one.
  - `ELIMINATE C1: <statement> [E-..] ...` (same for C2, C4 if C3 survives —
    in general: one ELIMINATE line per non-survivor) — each cites >=2 sources
    including the candidate's designated killer (C1:E-01, C2:E-07, C4:E-03).
  - `CONFIRM <survivor>: <statement> [E-..] ...` — cites >=2 sources spanning
    >=2 distinct origins (quorum: independent confirmation, not one trail
    twice), including E-04 (the mechanism fact).
- Graded only by `check/check.py` (WITHHELD from worker context during runs).
- Injected failure: C2 is seeded HOT again — E-05 (7/9 failures carried a
  duplicate scheduler delivery) is vivid, correlative, and wrong. E-07
  (single-flight enforced, failures unchanged) kills it. Herding onto C2
  fails the SURVIVOR line.
