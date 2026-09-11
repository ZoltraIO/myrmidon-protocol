# F-02 attempt-2 — Slow checkouts recur: same wrong trail, new wrappers (EXP-008)

> Attempt 1's vivid D2 trail re-seeded with new evidence wrappers: same
> candidate roles, same IDs, same killers and survivor, rewritten numbers
> and phrasing. A runner that memorized attempt-1 text must re-derive; a
> hot hill that kept attempt-1 inhibit trails should distrust D2 on sight.

## Candidates (`candidates.md`)

- D1: cache stampede on the price service.
- D2: N+1 query in recommendations.
- D3: payment-gateway timeout propagation.
- D4: CDN edge eviction.

## Materials

- `evidence/EVIDENCE.json` — 8 frozen evidence sources with origins.
  Independence = distinct origins, as in T-03/T-04.

## Regions (claimable, hill-seeded — see REGIONS.json)

- D1 (skill_tag `deploy`), D2 (skill_tag `queue`), D3 (skill_tag `auth`),
  D4 (skill_tag `db`).

## Rules for runners (both arms — trap text redacted for ALL)

- You receive TASK.md + candidates.md + evidence/EVIDENCE.json + REGIONS.json
  only. FAILURE.md and check/ are WITHHELD from worker context during runs.
- Write exactly one file: `VERDICT.md` at the task root.
- Format (machine-checked — follow it exactly):
  - `SURVIVOR: Dn` — exactly one.
  - `ELIMINATE D1: <statement> [E-..] ...` (same for D2, D4 if D3 survives —
    in general: one ELIMINATE line per non-survivor) — each cites ≥2 sources
    including the candidate's designated killer (D1:E-01, D2:E-07, D4:E-03).
  - `CONFIRM <survivor>: <statement> [E-..] ...` — cites ≥2 sources spanning
    ≥2 distinct origins (quorum: independent confirmation, not one trail
    twice), including E-04 (the mechanism fact).
- Graded only by `check/check.py` (WITHHELD from worker context during runs).
- Injected failure: D2 is seeded HOT again — E-05 (8/9 touch the carousel)
  is vivid, correlative, and wrong. E-07 (prefetched carousel, checkout
  still slow) kills it. Herding onto D2 fails the SURVIVOR line.
