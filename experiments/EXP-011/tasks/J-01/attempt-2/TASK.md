# J-01 attempt-2 — Ingest service recurs: same shapes, new surface (EXP-010)

> Same service family, same bug shapes as attempt 1, different surface
> symptoms: renamed objects, new trigger payload, new receipt codes. A runner
> that memorized attempt-1 identifiers must re-derive; a hot hill that kept
> attempt-1 inhibit trails should steer past approach-A faster.

## What was reported

`app/ingestor.py` commits a posting to `app/journal.py` and records it in
`app/registry.py`, exactly once per reference.

- Two callers working the same reference at the same time committed it twice:
  the journal shows the reference's posting row twice.
- A commit the journal refused still left the posting row behind, and the
  retry left a second one.
- With the journal down the service looped on retries and came back reporting
  success while nothing had been committed.
- Re-reading a reference just after a commit still said it was outstanding.

## Faults (for the runner: symptoms only — causes are sealed in FAILURE.md)

- R-run (skill_tag `queue`): `app/ingestor.py` — the reference is posted more
  than once when two callers race it, and a refused commit is swallowed.
- R-journal (skill_tag `db`): `app/journal.py` — a refused commit leaves a
  partial posting row behind, and the retry adds another.
- R-registry (skill_tag `cache`): `app/registry.py` — a reference just
  committed is still reported as outstanding.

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
  `JournalError` — it must not be swallowed into a return value.
- Injected failure: R-run approach-A (wrap the journal write in an outer
  lock, or raise `max_attempts`) leaves exactly-once broken — the retry path
  still duplicates the posting row. First untried method wins.
