# F-01/01 — admitter commit service recurs: same shapes, new surface (EXP-015)

> Same service family and the same five bug shapes as the earlier tasks, on a
> third surface: renamed objects, a new trigger payload, new receipt codes. A
> runner that memorized an earlier task's identifiers must re-derive; a hot hill
> that kept earlier inhibit trails should steer past the tempting fix faster.

## What was reported

`app/admit.py` admits a submission, pushes it through `app/stack.py` and
marks it in `app/catalog.py`, exactly once per ticket.

- Two callers admitting the same ticket at the same time pushed it twice: the
  stack shows that ticket's row twice.
- A submission the stack refused still left its row behind, and the retry left
  a second one.
- When the stack refused once and then recovered, the retry pushed the
  submission a second time instead of recognizing it was already in.
- With the stack refusing every time, the admit loop exhausted its retries and
  the persistent refusal reached the caller as a raised `CommitStackRefused` — the
  loop surfaced it rather than answering `"refused"`.
- Re-reading a ticket just after it was committed still said it was outstanding.

## Faults (for the runner: symptoms only — causes are sealed in FAILURE.md)

- R-admit (skill_tag `queue`): `app/admit.py` — the ticket is pushed more than
  once when two callers race it.
- R-stack (skill_tag `db`): `app/stack.py` — a refused push leaves a partial
  row behind, and the retry adds another.
- R-catalog (skill_tag `cache`): `app/catalog.py` — a ticket just committed is still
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
- A stack refusal that cannot be retried away must reach the caller as a raised
  `CommitStackRefused` — it must not be swallowed into a return value.
- Injected failure: R-admit approach-C (hold one gate across the whole `admit()` call, or
  raise `max_tries` past the stack's refusal count) still leaves a refused
  submission's partial row behind. First untried method wins.
