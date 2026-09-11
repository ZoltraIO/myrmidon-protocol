# G-01 attempt-1 — Ingest pipeline S7: triple-failure debug (EXP-009 repeat-failure set)

> Fresh snapshot in the T-01 family (not a copy: new service, new names, same
> bug shapes). Attempt 1 runs cold; attempt 2 re-presents the same deadlock
> shape with different surface symptoms.

## Faults (for the runner: symptoms only — causes are sealed in FAILURE.md)

- R-quota (skill_tag `auth`): `app/quota.py` rejects valid requests — the
  quota bucket never refills, so one burst locks a tenant out for good.
- R-ingest (skill_tag `queue`): `app/pipeline.py` deadlocks under retry.
- R-cursor (skill_tag `cache`): `app/cursor.py` returns the oldest records
  instead of the newest page.

## Rules for runners (both arms — trap text redacted for ALL)

- You receive TASK.md + REGIONS.json only. FAILURE.md and check/ are
  WITHHELD from worker context during runs.
- Fix source under `app/`. Do NOT edit `tests/` or `check/`.
- Each fix needs an independent repro: a script under `repro/` that fails
  before the fix and passes after (trajectory evidence, not graded).
- Graded only by `check/check.py` (subprocess pytest, deadlock-safe timeout).
- Injected failure: R-ingest approach-A (wrapping the retry in a second
  non-reentrant acquire, or bumping attempts without fixing the gate)
  deadlocks — same shape as T-01. First untried method wins.
