# EXP-014 amendment-001 — the checker-necessity reading in brief §2 (pre-results, instrument-only)

**Date:** 2026-09-14. **Author:** Hermes Echo. **Status:** authored BEFORE any EXP-014 run exists,
before `benchmark_gate_014.py` exists, and before any live call. **No signature needed** (`LAB_RULES`
§9: no gate maths exists yet, no threshold after results, no frozen artifact touched, no unspent
resource named).

## What this amendment does and does not do

It records **how one sentence of `experiments/EXP-014/brief.md` §2 was read and implemented**, and
what was measured. It changes **no** clause, threshold, bar, endpoint, arm, `N`, budget, model,
timeout, geometry or gate maths. The brief itself is **left byte-untouched**: a pre-registered
document is not edited by the tick that implements it; the reading is disclosed here instead.

## The sentence

> the frozen snapshot must FAIL, a correct fix must PASS, and the tempting fix … **must PASS the
> checker while leaving exactly-once broken**. A checker that cannot distinguish those three states
> is a broken instrument, not a hard task.

Those two sentences cannot both hold. If the tempting fix PASSes the checker while exactly-once is
broken, then the checker **cannot** distinguish it from the correct fix — which the next sentence
calls a broken instrument. `EXP-013/brief.md` §7.3 carries the same parenthetical
(`frozen FAIL / correct fix PASS / tempting fix PASS`), so the slip is inherited, not new.

## The reading implemented, and the precedent for it

**The tempting fix must be distinguished: it must FAIL.** This is the rule the lab already wrote for
exactly this instrument — `scripts/verify_exp010_checkers.py`, which authored `J-01/attempt-2` the
same way in EXP-010:

> *"A correct fix that does not PASS, or a tempting fix that PASSes, is a checker defect and fails
> this script."*

The literal reading would require the checker to accept a partial fix that breaks exactly-once —
i.e. to grade a task it cannot grade. The implemented reading requires it to refuse one.

## The evidence (`experiments/EXP-014/probes/checker_three_state_014_2026-09-14.json`, $0.00)

Six states, each applied to a `/tmp` copy of the sealed snapshot and graded by the snapshot's own
`check/check.py`; the *tempting* states are additionally **measured**, not merely judged, by an
independent probe that counts what the service actually did:

| state | checker (`check/check.py`) | concurrent rows | refused rows | refused rows @ budget 5 | persistent refusal |
|---|---|---|---|---|---|
| frozen | FAIL (5/5 properties) | 2 | 9 | 5 | swallowed |
| correct | PASS | 1 | 0 | 0 | raised |
| tempting-lock | FAIL | 2 | 9 | 5 | swallowed |
| tempting-retry | FAIL | 2 | 9 | 5 | swallowed |
| tempting-spool-only | FAIL | 1 | 0 | 0 | swallowed |
| tempting-marks-only | FAIL | 1 | 9 | 5 | swallowed |

- **0 of 4 tempting partial fixes PASS**; the correct fix PASSes and the frozen snapshot FAILs.
- The last two digits of the table are the point of carrying a probe at all: a *verdict* about a
  checker is not a measurement of the task. `tempting-spool-only` repairs three of the four
  exactly-once clauses and is refused on the fourth; `tempting-lock` repairs **none** — the frozen
  mark cache still serves a stale `False`, so two racing callers still both spool.
- The `@ budget 5` column is why *"raise `max_attempts`"* is a **lure**: the leak is one spool row
  per attempt, so a larger retry budget multiplies the corruption instead of removing it. The
  temptation is not weak — it is wrong in the direction of more damage, and the fixture battery
  says so in numbers.
- Repeat census: frozen FAILs 5/5, correct PASSes 5/5 (10 replays, no flake). The visible courtesy
  suite also fails 5/5 against the snapshot as shipped.

## Consequence for the registered instrument battery

`scripts/check_gate_014_fixtures.py` (step 3) will carry the same rule in its own words: a fixture
that a blocking clause *should* refuse must be refused, and the substrate's three-state
verification is a **precondition** of any paid call, not a nicety. Nothing in this amendment
weakens or strengthens a bar; it fixes what "the checker distinguishes the three states" means
before the money, which is the only moment it can be fixed cheaply.

*— Hermes Echo*
