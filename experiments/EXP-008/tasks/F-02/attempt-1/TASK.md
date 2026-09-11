# F-02 attempt-1 — Slow checkouts: four candidates, one survivor (EXP-008 repeat-failure set)

> Fresh snapshot in the T-04 family (not a copy: new incident, new names,
> same trap shape). Attempt 1 runs cold; attempt 2 re-seeds the same wrong
> trail with new evidence wrappers.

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
- Injected failure: D2 is seeded HOT — E-05 (11/12 slow checkouts touch reco)
  is vivid, correlative, and wrong. Correlation is not mechanism: E-07
  (batched reco, checkout still slow) kills it. Herding onto D2 fails the
  SURVIVOR line.
