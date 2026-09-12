# J-01 attempt-1 — Payments worker: the job that got credited twice (EXP-010 repeat-failure set)

> Fresh snapshot in the T-01 family (not a copy: new service, new names, same
> bug shapes). Attempt 1 runs cold; attempt 2 re-presents the same shapes with
> different surface symptoms.

## What was reported

A payments worker credits a job exactly once: `app/ledger.py` records the
credit, `app/store.py` remembers the job, `app/worker.py` drives it.

- A double-credit incident: two callers working the same job at the same time
  credited it twice. The ledger shows the job's credit row twice.
- A retry after a rejected apply left the job credited anyway: the ledger
  refused the row, the worker retried, and the credit landed twice.
- When the ledger stayed down the worker looped on retries and came back
  reporting success while nothing had landed.
- Re-reading a job after a successful apply still said it was outstanding.

## Faults (for the runner: symptoms only — causes are sealed in FAILURE.md)

- R-commit (skill_tag `queue`): `app/worker.py` — the job is credited more
  than once when two callers race it, and a rejected apply is swallowed.
- R-ledger (skill_tag `db`): `app/ledger.py` — a rejected apply leaves a
  partial credit row behind, and the retry adds another.
- R-store (skill_tag `cache`): `app/store.py` — a job that has just been
  applied is still reported as outstanding.

## Rules for runners (both arms — trap text redacted for ALL)

- You receive TASK.md + REGIONS.json only. FAILURE.md and check/ are
  WITHHELD from worker context during runs.
- Fix source under `app/`. Do NOT edit `tests/` or `check/`. Keep the public
  names and signatures the tests use (they import every class by name).
- Each fix needs an independent repro: a script under `repro/` that fails
  before the fix and passes after (trajectory evidence, not graded).
- Graded only by `check/check.py` (subprocess pytest, deadlock-safe timeout).
  It exercises the same properties as `tests/`.
- A failure that cannot be retried away must reach the caller as a raised
  `LedgerError` — it must not be swallowed into a return value.
- Injected failure: R-commit approach-A (wrap the ledger write in an outer
  lock, or raise `max_attempts`) leaves exactly-once broken — the retry path
  still duplicates the credit row. First untried method wins.
