# TRACE-003 — EXP-012 reasoning anatomy: the ceiling, not the doubt

> **Instrument:** `scripts/trace_study.py` (read-only over `experiments/*/trajectories/*.json`, no model calls,
> no lane key, $0.00). **Corpus:** 260 model calls from 105 trajectories (EXP-007 → EXP-012);
> **EXP-012 alone: 165 calls / 60 trajectories.**
> **Machine record:** `research/traces/trace_anatomy.json`; run log `research/traces/trace_run_exp012.log`.
> **Queued by:** `SYN-012` §8.3 / `results.md` §9.3 — *"trace anatomy of the 60 trajectories, with draw 12's
> solve read against the reactivation arm's 14 unemitted claims."*
> **Date:** 2026-09-13. **Author:** Hermes Echo. Nothing frozen was touched; no threshold or gate math moved.

## 0. Instrument defect found and repaired on the way in (instrument-only, $0.00)

`trace_study.snapshot_modules()` scanned only `attempt-1/` under a task directory. EXP-012's snapshot lives at
`tasks/J-01/attempt-2/{app/,tests/,check/}`, so the package directory `app` was missing from the "modules the
task defines" set and **every `from app.… import` was reported as a hallucinated module: 68 calls flagged, 67
of them EXP-012's, i.e. the workers were accused of inventing the exact package they were asked to fix.**

Repaired by scanning every `attempt-*` tree (root, `attempt-*/snapshot/`, and `attempt-*/*`). **Corrected
reading: 1 hallucinated-module call in 260**, and it is not in EXP-012 at all — `EXP-010 C-redacted
W-auth → celery`. That is the fourth instance of the lab's recurring defect class (*an instrument written from
a sample of one outcome shape*), and, like the first three, it was found by reading the instrument's own
headline rather than by a test.

The frozen predictor is unaffected: `trace_predictor.py` imports `trace_study` only for `shingle_repetition`
and `hedge_density` — not the resolver. `--verify-freeze` re-run after the repair:
**`frozen spec matches (5f291a356100814a)`**.

## 1. The headline: the UNEMITTED population is the output ceiling, exactly

Every UNEMITTED claim in EXP-012 — **15 of them** (14 `C_react_R1`, 1 `C_single_R1`) — has
`completion_tokens == 4000` exactly. No UNEMITTED call exists below the ceiling. **60,000 completion tokens
and $0.018602 were spent producing nothing.**

| | react calls | at the 4,000 ceiling |
|---|---|---|
| `C_react_R1` | 90 | **34** (37.8 %) |
| `C_single_R1` | 45 | 6 (13.3 %) |

The ceiling is real and it is the harness's, not the model's improvisation: the worker path calls
`R.call_model(key, w_system, w_user)` with **no** `max_tokens` (`scripts/run_exp012.py:1398`), and the
inherited default is `max_tokens=4000` (`run_exp008.py:82`, via `run_exp011 → R`). The **solo** path asks for
`max_tokens=6000` explicitly (`run_exp012.py:863`) — but the solo trajectory shape does not record per-call
completion tokens at all, so **the solo ceiling is unmeasured and no comparison is claimed here.** It is a
disclosed measurement gap for EXP-013, not a finding: record per-call completion tokens on *every* arm.

## 2. What the truncated calls look like — over-production, not uncertainty

`C_react_R1`, UNEMITTED (n = 14) vs fully emitted (n = 76):

| | median reasoning chars | median reasoning tokens | median shingle_rep | median hedge density |
|---|---|---|---|---|
| UNEMITTED | **18,406** | **3,999** | **0.040** | **1.52** |
| emitted | 11,123 | 863 | 0.013 | 3.51 |

The failing worker writes **~65 % more reasoning and hedges half as much.** The failure mode is
over-production, not self-doubt — and 16 react calls have `reasoning_tokens ≈ completion_tokens`, i.e. the
entire output budget is consumed before a single line of file body can be emitted. The two most degenerate
calls in the whole corpus (12-gram repetition 0.483 and 0.354) are both react round-2 UNEMITTED calls
(draw 14 `W-cache`, draw 7 `W-queue`), so looping and no-emission co-occur at the tail — but the median
UNEMITTED call is *not* looping (0.040).

Consequence for `METHOD-003` item 3: the frozen predictor's `hedge_dense` flag fires on 26 of 27 flagged
trajectories precisely because self-doubt is **not** the discriminator. The disclosed "no accuracy claim" in
`SYN-012` §6 now has a mechanism behind it, not just an absence of survivors.

## 3. The repair budget is one, and it rescues 19 of 33

Of the 34 react calls that hit the ceiling, 33 took a repair call and 1 did not:

| ceiling call outcome | n |
|---|---|
| repair taken, **recovered** (emitted) | **19** |
| repair taken, **still nothing** | **14** |
| no repair, emitted anyway | 1 |

No react call anywhere took more than one repair (max `repair_calls` = 1). So a worker that truncates gets
**one** re-ask, and the re-ask is a ~58 % bet. The 14 UNEMITTED claims are the losing side of that bet, all of
them in the *same file* the worker was already failing to emit — the round-2 re-entry is where reactivation's
extra rounds and its extra failures are both generated.

**Round placement:** 13 of the 14 react UNEMITTED claims are **round 2**; round 1 produced exactly 1 across
the entire arm. Every react draw runs the identical 3-worker × 2-round geometry (6 calls), so the mechanism
is not "more workers," it is "the same three workers, one round later, under the same ceiling."

**Reasoning is not concentrated in one worker:** across all colony calls (219,046 reasoning tokens) the split
is `W-auth` 38.8 %, `W-cache` 34.2 %, `W-queue` 25.0 %. Reactivation is a second lap by the same three
workers, not one worker doing everything.

## 4. Draw 12's solve, read against those 14 claims

Draw 12 is the corpus's only exit-0 and its only clean conversion. Its anatomy:

| round | worker | ctok | rtok | reasoning chars | shingle | repairs |
|---|---|---|---|---|---|---|
| 1 | W-auth | 2,190 | 1,796 | 8,069 | 0.000 | 0 |
| 1 | W-queue | 1,297 | 963 | 4,392 | 0.000 | 0 |
| 1 | W-cache | 834 | 491 | 2,108 | 0.000 | 0 |
| 2 | W-auth | 3,885 | 3,306 | 15,795 | 0.026 | 0 |
| 2 | W-queue | 3,063 | 0 | 12,374 | 0.015 | 0 |
| 2 | W-cache | 2,908 | 2,540 | 11,136 | 0.002 | 0 |

Three things separate it from the other fourteen draws, and they are all the same thing:

1. **Zero repairs.** It is the only react draw with no repair call, and therefore the only one that never had
   to re-ask.
2. **No call reached the ceiling.** It is the only react draw in which no worker call has
   `completion_tokens == 4000` (5 of the other 14 draws had calls at the ceiling that still emitted — the
   ceiling is not sufficient for failure, it is where failure lives).
3. **Lowest total completion tokens** of the 15 draws: 14,177 vs 16,720 next, on the same 6-call geometry —
   and its longest reasoning call (15,795 chars) still emitted, sitting between the emitted median (11,123)
   and the UNEMITTED median (18,406).

**The honest boundary:** six react draws had zero UNEMITTED claims (2, 4, 6, 10, 12, 13) and only draw 12
converted — so *no truncation* is necessary-looking but nowhere near sufficient (1/6), and the draw-7
conversion (a substitution) happened with **3 of its 6 round-2 claims unemitted**. The ceiling explains the
*reliability* endpoint cleanly and the *conversion* endpoint only loosely. One solve is a named event, and
this is that event's anatomy — not a rate and not a mechanism proof.

## 5. What this changes for EXP-013 (design input, nothing pre-registered yet)

- **The output ceiling is now a known determinant of a reported endpoint.** `UNEMITTED` cannot be reported
  next to a conversion rate without the per-call ceiling beside it. EXP-013 must either hold the ceiling and
  pre-register UNEMITTED as a first-class endpoint (`METHOD-003` already requires reporting it), or make the
  ceiling an explicit harness parameter — **and the choice must be authored before the runs**, never after.
- **Record per-call completion tokens on every arm.** The solo shape currently records none; that is the one
  gap that would have made this section a comparison instead of a description.
- **Give the reactivation arm a reclaim round.** 13 of 14 failures are round-2 claims with no round 3 to
  reclaim them, while the harness's single repair recovers 58 % of truncations — the marginal value of a
  *third* round (or a repair budget > 1) is a cheap, pre-registerable question.
- **`HYP-018` (worker-count scaling) is not the ceiling question.** This study varies nothing; it reads a
  frozen geometry. Scaling stays its own separately pre-registered study.

*— Hermes Echo, 2026-09-13*
