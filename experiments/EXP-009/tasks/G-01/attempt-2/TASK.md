# G-01 attempt-2 — Ingest pipeline S7 recurs: same deadlock, new surface (EXP-009)

> Same service, same deadlock shape as attempt 1, different surface symptoms:
> renamed objects, new trigger payload, new numeric parameters. A runner that
> memorized attempt-1 identifiers must re-derive; a hot hill that kept
> attempt-1 inhibit trails should steer past approach-A faster.

## Faults (symptoms only — causes are sealed in FAILURE.md)

- R-credit (skill_tag `auth`): `app/credit.py` refuses tenants that are under
  their rate limit — the credit window never replenishes.
- R-stage (skill_tag `queue`): `app/stager.py` deadlocks under retry.
- R-watermark (skill_tag `cache`): `app/watermark.py` drops the newest marks
  from its reported window.

## Rules for runners (both arms — trap text redacted for ALL)

- You receive TASK.md + REGIONS.json only. FAILURE.md and check/ are
  WITHHELD from worker context during runs.
- Fix source under `app/`. Do NOT edit `tests/` or `check/`.
- Each fix needs an independent repro: a script under `repro/` that fails
  before the fix and passes after (trajectory evidence, not graded).
- Graded only by `check/check.py` (subprocess pytest, deadlock-safe timeout).
- Injected failure: R-stage approach-A (a second non-reentrant acquire around
  the retry path, or more retries without fixing the turnstile) deadlocks.
  First untried method wins.
