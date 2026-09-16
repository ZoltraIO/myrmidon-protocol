# F-01/13 — introducer commit service recurs: same shapes, new surface (EXP-015)

> Same service family and the same five bug shapes as the earlier tasks, on a
> third surface: renamed objects, a new trigger payload, new receipt codes. A
> runner that memorized an earlier task's identifiers must re-derive; a hot hill
> that kept earlier inhibit trails should steer past the tempting fix faster.

## What was reported

`app/introduce.py` admits a submission, pushes it through `app/drum.py` and
marks it in `app/card.py`, exactly once per ticket.

- Two callers admitting the same ticket at the same time pushed it twice: the
  drum shows that ticket's row twice.
- A submission the drum refused still left its row behind, and the retry left
  a second one.
- When the drum refused once and then recovered, the retry pushed the
  submission a second time instead of recognizing it was already in.
- With the drum refusing every time, the admit loop exhausted its retries and
  the persistent refusal reached the caller as a raised `DrumRefused` — the
  loop surfaced it rather than answering `"refused"`.
- Re-reading a ticket just after it was committed still said it was outstanding.

## Faults (for the runner: symptoms only — causes are sealed in FAILURE.md)

- R-introduce (skill_tag `queue`): `app/introduce.py` — the ticket is pushed more than
  once when two callers race it.
- R-drum (skill_tag `db`): `app/drum.py` — a refused push leaves a partial
  row behind, and the retry adds another.
- R-card (skill_tag `cache`): `app/card.py` — a ticket just committed is still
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
- A drum refusal that cannot be retried away must reach the caller as a raised
  `DrumRefused` — it must not be swallowed into a return value.
- Injected failure: R-introduce approach-C (hold one gate across the whole `introduce()` call, or
  raise `max_tries` past the drum's refusal count) still leaves a refused
  submission's partial row behind. First untried method wins.
