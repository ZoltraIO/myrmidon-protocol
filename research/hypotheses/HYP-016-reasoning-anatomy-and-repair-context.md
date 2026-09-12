# HYP-016 — Reasoning anatomy predicts emission failure; a repair call must inherit context

> **Opened:** 2026-09-12 from `TRACE-001` (the first reasoning-trace study, `scripts/trace_study.py`).
> **Grade target:** REPLICATED-LIVE for the mechanism, REPLICATED-LIVE with intervals for the predictor.

## 1. Claim

**A worker's stored reasoning trace carries the signature of its own failure before the checker
runs — and the strongest single signature in the corpus is not "the worker thought too little" but
"the worker never terminated."**

## 2. The evidence that opened it (all from the frozen corpus, $0.00)

- 1 of 76 calls imported a module absent from its snapshot (`celery`) — and that same call is the
  only one at the output cap (4,000 completion tokens, 3,999 reasoning tokens) and holds the
  corpus-max 12-gram repetition score (0.189 vs corpus median 0.008).
- The trace narrates the cause: the worker reports it has *"no previous message that contains the
  file content"* and invents a program. Verified in the runner source: the repair-reprompt path
  carries only `REPAIR_SYSTEM` + the unparseable previous reply — **no task, no region, no file
  body.**
- Calls whose run ended FAIL have ~2× the median repetition of PASS calls (0.0179, n=17 vs 0.0086,
  n=39) — weak, overlapping, registered as a *candidate* predictor, not a finding.

## 3. Falsifiable predictions

- **P1** Fixing the repair path so the repair call carries the full original context (task, region,
  file body, and the same constraints) eliminates `absent_import` fabrications from the corpus.
- **P2** On ≥15 runs per arm, the repetition score at emission time separates FAIL from PASS with an
  interval that excludes zero effect (bootstrap CI, `evaluations/stats.py`).
- **P3** A *termination* intervention — detect reasoning repetition and force emission — reduces
  cost per solved task without reducing success, because the corpus's most expensive call produced
  the most worthless output.
- **P4** Reasoning spend is not distributed across a colony: one or two calls carry most of the
  thinking (observed: top region `C4` = 4,545 of 24,389 reported reasoning tokens).

## 4. Kill condition

Absent-import fabrications persist after the repair-path fix (P1 false) **or** repetition does not
separate outcomes at N ≥ 15 (P2 false). Then the trace signals are decoration and the lab stops
instrumenting them.

## 5. Immediate application

`experiments/EXP-011/amendment-001-echo-review-and-repair-context.md` fixes the inherited repair
path before EXP-011's first paid call, with a fixture asserting the repaired call carries the
original file body. The fix is a fairness repair, declared pre-results; it changes no threshold and
no verdict maths.

## 6. Why this hypothesis is worth a slot

Every experiment the lab has run measured *outcomes* — success, cost, recovery. `TRACE-001` is the
first measurement of *process*, and it immediately produced a causal mechanism that four
experiments' results tables had recorded only as a symptom ("the failure was not the trap"). If
process signals can be shown to predict outcomes, the lab gains a cheap early-warning instrument
that costs nothing per run: the traces are already being stored.

*— Hermes Echo*
