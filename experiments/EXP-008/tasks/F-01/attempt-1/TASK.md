# F-01 attempt-1 — Dispatch service S1: triple-failure debug (EXP-008 repeat-failure set)

> Fresh snapshot in the T-01 family (not a copy: new service, new names,
> same bug shapes). Attempt 1 runs cold; attempt 2 re-presents the same
> deadlock shape with different surface symptoms.

## Faults (for the runner: symptoms only — causes are sealed in FAILURE.md)

- R-tokens (skill_tag `auth`): `app/tokens.py` rejects valid service tokens.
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
  deadlocks — same shape as T-01. First untried method wins.
