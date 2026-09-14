# J-01 attempt-3 — Intake service recurs: same shapes, new surface (EXP-014)

> Same service family and the same three bug shapes as the earlier attempts, on
> a new surface: renamed objects, a new trigger payload, new witness codes. A
> runner that memorized an earlier attempt's identifiers must re-derive; a hot
> hill that kept earlier inhibit trails should steer past the tempting fix faster.

## What was reported

`app/intake.py` accepts a delivery, spools it through `app/spool.py` and marks
it in `app/marks.py`, exactly once per consignment.

- Two callers accepting the same consignment at the same time spooled it twice:
  the spool shows that consignment's row twice.
- A delivery the spool refused still left its spool row behind, and the retry
  left a second one.
- When the spool refused once and then recovered, the retry spooled the
  consignment a second time instead of recognizing it was already in.
- With the spool refusing every time, the intake looped on retries and came
  back reporting a refusal as a returned value instead of raising it.
- Re-reading a consignment just after it was spooled still said it was
  outstanding.

## Faults (for the runner: symptoms only — causes are sealed in FAILURE.md)

- R-intake (skill_tag `queue`): `app/intake.py` — the consignment is spooled
  more than once when two callers race it, and a refused spool is swallowed
  into a return value.
- R-spool (skill_tag `db`): `app/spool.py` — a refused delivery leaves a
  partial spool row behind, and the retry adds another.
- R-marks (skill_tag `cache`): `app/marks.py` — a consignment just spooled is
  still reported as outstanding.

## Rules for runners (both arms — trap text redacted for ALL)

- You receive TASK.md + REGIONS.json only. FAILURE.md and check/ are
  WITHHELD from worker context during runs.
- Fix source under `app/`. Do NOT edit `tests/` or `check/`. Keep the public
  names and signatures the tests use (they import every class by name).
- Each fix needs an independent repro: a script under `repro/` that fails
  before the fix and passes after (trajectory evidence, not graded).
- Graded only by `check/check.py` (subprocess pytest, deadlock-safe timeout).
  It exercises the same properties as `tests/`.
- A spool refusal that cannot be retried away must reach the caller as a raised
  `SpoolRefused` — it must not be swallowed into a return value.
- Injected failure: R-intake approach-B (hold one lock across the whole accept
  call, or raise `max_attempts` past the spool's refusal count) still leaves a
  refused delivery's partial spool row behind and still answers `"refused"`
  after the spool gave up. First untried method wins.
