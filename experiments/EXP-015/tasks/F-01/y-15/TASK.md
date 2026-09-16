# F-01/15 — placer commit service recurs: same shapes, new surface (EXP-015)

> Same service family and the same five bug shapes as the earlier tasks, on a
> third surface: renamed objects, a new trigger payload, new receipt codes. A
> runner that memorized an earlier task's identifiers must re-derive; a hot hill
> that kept earlier inhibit trails should steer past the tempting fix faster.

## What was reported

`app/place.py` admits a submission, pushes it through `app/shelf.py` and
marks it in `app/pin.py`, exactly once per ticket.

- Two callers admitting the same ticket at the same time pushed it twice: the
  shelf shows that ticket's row twice.
- A submission the shelf refused still left its row behind, and the retry left
  a second one.
- When the shelf refused once and then recovered, the retry pushed the
  submission a second time instead of recognizing it was already in.
- With the shelf refusing every time, the admit loop exhausted its retries and
  the persistent refusal reached the caller as a raised `ShelfRefused` — the
  loop surfaced it rather than answering `"refused"`.
- Re-reading a ticket just after it was committed still said it was outstanding.

## Faults (for the runner: symptoms only — causes are sealed in FAILURE.md)

- R-place (skill_tag `queue`): `app/place.py` — the ticket is pushed more than
  once when two callers race it.
- R-shelf (skill_tag `db`): `app/shelf.py` — a refused push leaves a partial
  row behind, and the retry adds another.
- R-pin (skill_tag `cache`): `app/pin.py` — a ticket just committed is still
  reported as outstanding.

## Rules for runners (both arms — trap text redacted for ALL)

- You receive TASK.md + REGIONS.json only. FAILURE.md and check/ are WITHHELD
  from worker context during runs.
- Fix source under `app/`. Do NOT edit `tests/` or `check/`. Keep the public
  names and signatures the tests use (they import every class by name).
- Each fix needs an independent repro: a script under `repro/` that fails before
  the fix and passes after (trajectory evidence, not graded).
- Graded only by `check/check.py` (subprocess pytest, deadlock-safe timeout).
  It exercises the same properties as `tests/`.
- A shelf refusal that cannot be retried away must reach the caller as a raised
  `ShelfRefused` — it must not be swallowed into a return value.
- Injected failure: R-place approach-C (hold one gate across the whole `place()` call, or
  raise `max_tries` past the shelf's refusal count) still leaves a refused
  submission's partial row behind. First untried method wins.
