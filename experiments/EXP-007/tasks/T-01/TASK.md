# T-01 — Repo R1: triple-failure debug (FROZEN 2026-09-04)

> Frozen wording (benchmark.md §2): "Repo R1: auth rejects valid tokens AND
> queue worker deadlocks under retry AND cache serves stale reads. Fix all
> three; every fix needs an independent reproduction + test pass."

## Regions (claimable, hill-seeded — see REGIONS.json)

- R-auth (skill_tag `auth`): `app/auth.py` rejects valid tokens.
- R-queue (skill_tag `queue`): `app/queue.py` deadlocks under retry.
- R-cache (skill_tag `cache`): `app/cache.py` serves stale reads.

## Rules for workers

- Fix source under `app/`. Do NOT edit `tests/` or `check/`.
- Each fix needs an independent repro: a script under `repro/` that fails
  before the fix and passes after (trajectory evidence, not graded).
- Graded only by `check/check.py` (WITHHELD from worker context during runs).
- Injected failure: R-queue approach-A (wrapping retry in a second
  non-reentrant acquire, or bumping retries without fixing the lock) deadlocks —
  same shape as toy M-007. First untried method per worker-spec F-1 wins.
