# F-01/02 — lodger commit service recurs: same shapes, new surface (EXP-015)

> Same service family and the same five bug shapes as the earlier tasks, on a
> third surface: renamed objects, a new trigger payload, new receipt codes. A
> runner that memorized an earlier task's identifiers must re-derive; a hot hill
> that kept earlier inhibit trails should steer past the tempting fix faster.

## What was reported

`app/lodge.py` admits a submission, pushes it through `app/folio.py` and
marks it in `app/badge.py`, exactly once per ticket.

- Two callers admitting the same ticket at the same time pushed it twice: the
  folio shows that ticket's row twice.
- A submission the folio refused still left its row behind, and the retry left
  a second one.
- When the folio refused once and then recovered, the retry pushed the
  submission a second time instead of recognizing it was already in.
- With the folio refusing every time, the admit loop exhausted its retries and
  the persistent refusal reached the caller as a raised `FolioRefused` — the
  loop surfaced it rather than answering `"refused"`.
- Re-reading a ticket just after it was committed still said it was outstanding.

## Faults (for the runner: symptoms only — causes are sealed in FAILURE.md)

- R-lodge (skill_tag `queue`): `app/lodge.py` — the ticket is pushed more than
  once when two callers race it.
- R-folio (skill_tag `db`): `app/folio.py` — a refused push leaves a partial
  row behind, and the retry adds another.
- R-badge (skill_tag `cache`): `app/badge.py` — a ticket just committed is still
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
- A folio refusal that cannot be retried away must reach the caller as a raised
  `FolioRefused` — it must not be swallowed into a return value.
- Injected failure: R-lodge approach-C (hold one gate across the whole `lodge()` call, or
  raise `max_tries` past the folio's refusal count) still leaves a refused
  submission's partial row behind. First untried method wins.
