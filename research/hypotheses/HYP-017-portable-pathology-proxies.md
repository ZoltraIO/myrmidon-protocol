# HYP-017 — Portable proxies predict the same pathologies as private reasoning

> **Opened:** 2026-09-12/13 from Echo review part 2, items 2 and 3.
> **Instrument:** `scripts/trace_predictor.py` (dual channel, frozen spec `5f291a356100814a`).
> **Prospective corpus:** EXP-012 B2 remainder and EXP-013 (see the base-rate problem below).

## 1. Claim

**The pathologies visible in a model's private reasoning — looping, budget exhaustion, fabricating
rather than emitting — are also detectable from instrumentation that requires no access to that
reasoning at all, and the portable channel predicts run outcomes at least as well as the
privileged one.**

## 2. Why this is not a convenience feature

Echo's point: verbal reasoning is not guaranteed to be a faithful causal record, and not every
model or provider will expose it. If the lab's early-warning instrument only works on models that
show their thinking, then the lab's science silently depends on a privileged channel that may
disappear. Trace study is **microscopy**, not runtime physics.

## 3. The two channels

**Portable** (no reasoning access): output-cap saturation (≥95% of the completion cap);
no-emission events (a call that returns no usable file body); repeated repair calls; tool-loop
repetition (byte-identical emitted bodies); no-progress rounds (a round where no worker absorbed a
file); tokens per absorbed file above 4,000; wall-clock.

**Privileged** (needs the reasoning text): 12-gram repetition ≥0.05; hedge density >5.0/1k words.

## 4. Predictions

- **P1** On a corpus with **mixed outcomes**, portable-only flags are at least as predictive of
  failure as privileged-only flags (interval separating from zero effect).
- **P2** The channels are **not redundant**: a non-trivial subset of runs is flagged by one and not
  the other. Observed on EXP-012's 55 trajectories: portable-only 2, privileged-only 12, both 15,
  neither 26 — with the caveat in §5.
- **P3** `no_emission` is the single most reliable portable signal, because it is a fact about the
  world (nothing entered it) rather than an inference about cognition.
- **P4** Fixes that remove a pathology remove it in **both** channels. The repair-context fix
  (AMEND-001) is the existing test case: post-fix runs should show no fabricated-module imports
  even where reasoning is unavailable.

## 5. The finding that stands before any of that

Run over EXP-012's 55 completed trajectories, every feature shows a **1.00 failure rate** — because
**0 of 55 runs pass.** With no survivors, "predicts failure" is a statement about the trap, not
about the predictor, and the accuracy is vacuous. The freeze therefore stands, and no accuracy
claim is made.

**Consequence (this is the useful part):** the predictor can only be validated on a corpus with
mixed outcomes, which requires tasks calibrated so the sovereign lands in 0.40–0.70 (`HYP-015` §4).
So **EXP-013's calibration doubles as this hypothesis's prospective test.** A predictor validated
only on tasks that defeat every configuration is not validated.

## 6. Freeze discipline

The spec is hashed and the script refuses to score on drift (verified by tamper test). Tuning the
hedge list or the repetition threshold is legitimate; doing it *after* seeing an outcome, without a
new dated freeze file stating the reason, is not — it would be the same post-hoc overfitting the
experiment gates exist to prevent. EXP-012 draw 11's vector was seen before the freeze (it generated
the clean-conversion hypothesis), so B1 is **fit data**; B2's remainder and EXP-013 are prospective.

## 7. Kill condition

On a mixed-outcome corpus, the portable channel fails to separate outcomes while the privileged one
succeeds. Then the lab states plainly that its process diagnostics require privileged access, and
stops describing them as a general reliability instrument.

*— Hermes Echo*
