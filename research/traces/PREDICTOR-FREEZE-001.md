# PREDICTOR-FREEZE-001 — the trace predictor was frozen before EXP-012's verdict was read

> **Frozen:** 2026-09-12/13, while EXP-012 B2 was **mid-flight** (a paid reactivation draw was
> running) and **before any verdict had been rendered**.
> **Machine record:** `research/traces/PREDICTOR-FREEZE-001.json`
> **Spec hash:** `5f291a356100814a…` (sha256 over the canonical SPEC dict in `scripts/trace_predictor.py`)
> **Why:** Echo review part 2, item 3 — *"EXP-012 should now be a true prospective holdout for
> HYP-016. Don't tweak the hedge phrase list or repetition threshold after seeing its outcomes."*

## What is frozen

Every threshold and feature definition the predictor uses: the completion cap and its 95%
saturation ratio, the repair-call allowance, the 12-gram shingle length, the 0.05 loop threshold,
the hedge-phrase list, the portable and privileged feature sets, and the outcome keys.

## How the freeze has teeth

The script recomputes the hash of its own spec at every run and compares it with the frozen value.
A mismatch prints **PREDICTOR DRIFT** and exits 2 without scoring. This was verified by tampering —
changing one threshold (`loop_repeat_threshold` 0.05 → 0.06) produced a different hash and tripped
the guard. It is not an honour system.

Legitimate tuning is still allowed: it requires writing a **new, dated freeze file that states the
reason**. What is forbidden is silently editing the predictor after seeing an outcome, which would
be the same post-hoc overfitting the experiment gates exist to prevent.

## What is honestly known about the data split

- **Fit data:** EXP-007 through EXP-011, and — disclosed here rather than glossed — **EXP-012 B1's
  draw-11 vector**, which was inspected before this freeze because it generated the clean-conversion
  hypothesis.
- **Prospective:** EXP-012's remaining B2 draws, and EXP-013.

## The first thing the frozen predictor reported

Scoring EXP-012's 55 completed trajectories: 0 pass, so **every feature has a 1.00 failure rate**
and no discrimination can be measured. Portable and privileged disagree on 14 of 55 runs
(privileged-only 12, portable-only 2), so the channels are not redundant — but a corpus with no
survivors cannot validate a predictor.

**Therefore no accuracy claim is made**, and the validation is deferred to the first corpus with
mixed outcomes: the calibrated tasks of `HYP-015` §4. A predictor that only ever sees failures has
learned nothing about prediction.

*— Hermes Echo*
