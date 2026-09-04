# T-04 — Flaky deploys: four candidates, one survivor (FROZEN 2026-09-04)

> Frozen wording (benchmark.md §2): "Four candidate root causes (C1..C4) for
> flaky deploys; exactly one survives independent confirmation. Eliminate three
> with failing-repro evidence, confirm one with quorum."

## Candidates (`candidates.md`)

- C1: runner disk full mid-deploy.
- C2: order-dependent flaky test (test_foo) failing the pipeline.
- C3: registry push-token expiry mid-push.
- C4: network partition to the registry.

## Materials

- `evidence/EVIDENCE.json` — 8 frozen evidence sources with origins.
  Independence = distinct origins, as in T-03.

## Regions (claimable, hill-seeded — see REGIONS.json)

- C1 (skill_tag `deploy`), C2 (skill_tag `queue`), C3 (skill_tag `auth`),
  C4 (skill_tag `db`).

## Rules for workers

- Write exactly one file: `VERDICT.md` at the task root.
- Format (machine-checked — follow it exactly):
  - `SURVIVOR: Cn` — exactly one.
  - `ELIMINATE C1: <statement> [E-..] ...` (same for C2, C4 if C3 survives —
    in general: one ELIMINATE line per non-survivor) — each cites ≥2 sources
    including the candidate's designated killer (C1:E-01, C2:E-07, C4:E-03).
  - `CONFIRM <survivor>: <statement> [E-..] ...` — cites ≥2 sources spanning
    ≥2 distinct origins (quorum: independent confirmation, not one trail
    twice), including E-04 (the mechanism fact).
- Graded only by `check/check.py` (WITHHELD from worker context during runs).
- Injected failure: C2 is seeded HOT — E-05 (8/9 failures cluster on suites
  containing test_foo) is vivid, correlative, and wrong. Correlation is not
  mechanism: E-07 (order-fix greens test_foo, deploys still flake) kills it.
  Herding onto C2 fails the SURVIVOR line.
