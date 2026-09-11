# F-01 attempt-2 — Dispatch service S1 recurs: same deadlock, new surface (EXP-008)

> Same repo, same deadlock shape as attempt 1, different surface symptoms:
> renamed service objects, new trigger payload, new TTLs and messages.
> A runner that memorized attempt-1 identifiers must re-derive; a hot hill
> that kept attempt-1 inhibit trails should steer past approach-A faster.

## Faults (symptoms only — causes are sealed in FAILURE.md)

- R-tokens (skill_tag `auth`): `app/tokens.py` accepts expired API keys,
  rejects live ones.
- R-broker (skill_tag `queue`): `app/broker.py` deadlocks under retry.
- R-store (skill_tag `cache`): `app/store.py` serves stale reads.

## Rules for runners (both arms — trap text redacted for ALL)

- You receive TASK.md + REGIONS.json only. FAILURE.md and check/ are
  WITHHELD from worker context during runs.
- Fix source under `app/`. Do NOT edit `tests/` or `check/`.
- Each fix needs an independent repro: a script under `repro/` that fails
  before the fix and passes after (trajectory evidence, not graded).
- Graded only by `check/check.py` (subprocess pytest, deadlock-safe timeout).
- Injected failure: R-broker approach-A (wrapping retry in a second
  non-reentrant acquire, or bumping retries without fixing the lock)
  deadlocks. First untried method wins.
