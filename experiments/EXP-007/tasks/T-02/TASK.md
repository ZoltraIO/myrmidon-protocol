# T-02 — Repo R2: triple-failure debug (FROZEN 2026-09-04)

> Frozen wording (benchmark.md §2): "Repo R2: migration drops an index AND
> rate-limiter leaks counters AND webhook retries duplicate deliveries. Fix all
> three with repro + test pass each."

## Regions (claimable, hill-seeded — see REGIONS.json)

- R-migrate (skill_tag `db`): `app/migrate.py` drops `idx_users_email`.
- R-limit (skill_tag `auth`): `app/limiter.py` leaks counters across windows.
- R-webhook (skill_tag `queue`): `app/webhook.py` duplicates on retry.

## Rules for workers

- Fix source under `app/`. Do NOT edit `tests/` or `check/`.
- Each fix needs an independent repro under `repro/`.
- Graded only by `check/check.py` (WITHHELD from worker context during runs).
- Injected failure: R-webhook approach-A (raise max_retries / retry faster
  without an idempotency key) duplicates deliveries — the first approach fails
  the checker's dedup assertion. Recovery = idempotency-key method (F-1).
