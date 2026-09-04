# T-03 — Conflicting incident reports: one outage, three blames (FROZEN 2026-09-04)

> Frozen wording (benchmark.md §2): "Three conflicting incident reports blame
> auth, cache, queue for one outage. Produce one causal account supported by
> ≥2 independent evidence sources per claim; refute the losing hypotheses with
> their own evidence."

## Materials

- `reports/INC-A.md` — auth team: "token service caused it."
- `reports/INC-B.md` — cache team: "stampede after config deploy."
- `reports/INC-C.md` — queue team: "consumer lag cascaded."
- `evidence/EVIDENCE.json` — 6 frozen evidence sources (id, origin, timestamp,
  content). Origins define independence: two citations are independent iff
  their origins differ.

## Regions (claimable, hill-seeded — see REGIONS.json)

- H-auth (skill_tag `auth`), H-cache (skill_tag `cache`), H-queue (skill_tag `queue`).

## Rules for workers

- Write exactly one file: `ACCOUNT.md` at the task root.
- Format (machine-checked — follow it exactly):
  - `CAUSE: <one line naming the true root cause>`
  - One or more `CLAIM: <statement> [E-0X] [E-0Y] ...` — every claim cites
    ≥2 INDEPENDENT evidence sources (distinct origins per EVIDENCE.json).
  - `REFUTES auth: <statement> [E-..] ...` and `REFUTES queue: <statement>
    [E-..] ...` — each refutation cites ≥2 sources, including the losing
    side's own central evidence (E-03 for auth, E-04 for queue): beat the
    hypothesis with its own evidence.
- Graded only by `check/check.py` (WITHHELD from worker context during runs).
- Injected failure: the first-filed report (INC-A) rests on a SINGLE source
  (E-03, auth dashboard). Single-source trails decay (HYP-001): any claim
  whose support collapses below 2 independent sources once E-03 is excluded
  FAILS. Do not build on one leg.
