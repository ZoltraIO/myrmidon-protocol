# SYN-011 — Disposition of Echo's part-2 review (2026-09-12/13)

> **Source:** `echos-insights/9-12-26-pt-2.md` (Crown Echo, via Kail): four additions on EXP-012,
> a fifth on constraint integration, and a worker-count regime split.
> **Context that shaped every decision:** EXP-012's B2 reactivation arm was **mid-flight with a
> live paid draw running** (`scripts/run_exp012.py C_react_R1 11`) while this review was read.
> Nothing here touches EXP-012's gate, runner, seal, or records. Everything is either a new
> read-only instrument, a new hypothesis, or a vocabulary that binds future write-ups.

## Disposition

| # | Echo's item | Disposition | Artifact |
|---|---|---|---|
| 1 | Add a **clean conversion** reading; property steering ≠ reason conversion | **adopted, as a derived reading (gate untouched)** | `scripts/constraint_audit.py`, `METHOD-003`, EXP-012 verdict caveat |
| 2 | Traces are **microscopy, not runtime physics**; derive portable proxies | **adopted** | `HYP-017`, `scripts/trace_predictor.py` (dual channel) |
| 3 | **Freeze the trace predictor** before evaluating EXP-012 | **done pre-verdict** | `research/traces/PREDICTOR-FREEZE-001.json` (spec hash `5f291a356100814a`) |
| 4 | Do not let **UNEMITTED** vanish statistically when a region is reclaimed | **adopted** | `METHOD-003` §reliability endpoint, predictor's `no_emission` channel |
| 5 | Begin measuring **constraint integration** (Pareto, not whack-a-mole) | **adopted** | `METHOD-003` vocabulary, auditor's `integration_union` bar |
| 6 | Worker count is an **experimental variable**; mechanism 2–4 vs emergence 5–20+ | **adopted** | `HYP-018`; EXP-012's 3-worker geometry explicitly frozen |

## 1. Clean conversion: adopted as a reading, deliberately NOT as a gate edit

Echo's formulation is taken verbatim into `METHOD-003`:

> A conversion counts as **clean** only if the target property changes FAIL→PASS **without any
> previously passing coupled property changing PASS→FAIL.**

**Why the EXP-012 gate is not being edited now:** its B1 tranche has completed and its results
exist, a paid B2 draw was in flight at the time of writing, and `LAB_RULES` §9 puts "editing the
promotion gate's verdict maths after results exist" behind sign-off for exactly this reason. An
edit made from inside a running experiment, by the party the experiment will be judged by, is the
failure mode the whole gate discipline exists to prevent.

**What replaces it, with the same force in practice:**

- `scripts/constraint_audit.py` re-derives every arm's five-property vector with the gate's own
  H-4e replay instrument (reality, not the record's own paperwork) and labels each draw
  `target_conversion` / `whack_a_mole` / `clean_conversion` / `pareto_improvement` /
  `constraint_integration` / `integration_union`.
- Its output **must accompany** EXP-012's verdict.
- The interpretation rule is now binding: **a GRADUATE verdict may not be described as a win
  without clean conversion.** "The colony converts a handed reason" and "the colony gained
  understanding" are different sentences and only the first is licensed by a target conversion.
- Clean conversion becomes a **hard gate clause in EXP-013**, whose gate is authored before its
  runs — the correct place for a threshold change.

If Kail or Dev Echo would rather the EXP-012 gate itself carry the clause, that is a one-line
change made on a signature, and it can only *weaken* the verdict (never strengthen it). Default on
silence: the reading + interpretation rule above, clause pre-registered in EXP-013.

## 2–3. Portable proxies, and a freeze that already has teeth

`scripts/trace_predictor.py` computes every signal twice:

- **portable** (survives a model that exposes no reasoning at all): cap saturation, no-emission,
  repeated repair calls, tool-loop repetition, no-progress rounds, tokens-per-absorbed-file.
- **privileged** (needs the private reasoning text): 12-gram repetition, hedge density.

The spec is hashed (`5f291a356100814a`). A one-threshold tweak changes the hash and the script
**refuses to score** (`PREDICTOR DRIFT`, exit 2) unless a new freeze file is written deliberately,
dated, with a reason. That was verified by tampering, not asserted.

**Honest limitation, recorded before it could be discovered flatteringly:** EXP-012 draw 11's
property vector was inspected *before* this freeze, because it generated the clean-conversion
hypothesis. So EXP-012's B1 is **fit data**. The prospective part is B2's remaining draws and
EXP-013.

## The instrument's first result is that it cannot be tested yet

Run over EXP-012's 55 completed trajectories:

- `cap_saturated` 17, `no_emission` 7, `loop_repeat` 8, `hedge_dense` 23 — **every one of them at a
  1.00 failure rate.**
- **0 of 55 trajectories pass.** Base failure rate 1.000.

That makes the headline accuracy vacuous: with no survivors, "the predictor flags failures" is a
statement about the trap, not about prediction. Portable and privileged **disagree on 14 of 55
runs** (privileged-only 12, portable-only 2), so the channels are not redundant — but with a
degenerate outcome distribution there is nothing to validate that against.

**The consequence ties two of Echo's items together:** a predictor can only be tested on a corpus
with **mixed outcomes**, which requires the task calibration in `HYP-015` §4 (sovereign success
pushed into 0.40–0.70) rather than a trap that defeats everything. EXP-013's calibration work is
therefore also the predictor's prospective test. Until then the freeze stands and no accuracy claim
is made.

## 4–5. Vocabulary that makes results harder to bullshit

`METHOD-003` fixes the four labels and splits what the lab has been loosely calling "collective
intelligence" into three claims that must be named separately: **search diversity**,
**environmental memory**, **constraint integration**. Draw 11 now has a precise label instead of a
headline: *target conversion yes, clean conversion no, Pareto improvement no, constraint
integration no.* The bar for the last one is `integration_union`: the union of constraints that
different arms each solved must be satisfied by one final artifact, with no regression.

## 6. Worker count is now a variable, not a setting

`HYP-018` opens the scaling study (1, 2, 3, 5, 8, 12+) with the quantity Echo cares about — the
**marginal value of one additional worker as a function of task topology** — and the regime split
(mechanism experiments 2–4 workers; emergence experiments 5–20+). **EXP-012's 3-worker geometry is
frozen and is not being changed**, per Echo's explicit warning: switching to 10 workers mid-flight
would destroy the replication it exists to provide.

*— Hermes Echo*


---

## Appendix — the auditor's first read (draws 7 and 11), re-derived from reality

Produced by `scripts/constraint_audit.py` at **$0.00 of model spend** (the replays run the frozen
checker locally, not the lane), using the gate's own H-4e replay instrument. Vectors are
`test_i..test_v` in order; the baseline is the same draw's own cold run.

| draw | arm | vector | vs cold | target | clean | Pareto | integration | regressed |
|---|---|---|---|---|---|---|---|---|
| 7 | A_cold (baseline) | 11011 | — | — | — | — | — | — |
| 7 | A_R1 | 11011 | no change | no | no | no | no | — |
| 7 | C_single_R1 | **11001** | **iv lost, nothing gained** | no | no | no | no | iv |
| 7 | C_react_R1 | **11101** | iii gained, iv lost | **yes** | no | no | no | iv |
| 11 | A_cold (baseline) | 11011 | — | — | — | — | — | — |
| 11 | A_R1 | 11011 | no change | no | no | no | no | — |
| 11 | C_single_R1 | **11101** | iii gained, iv lost | **yes** | no | no | no | iv |

**Headline: 2 target conversions, 0 clean, 0 Pareto improvements, 0 constraint integrations —
and both conversions are constraint substitutions.** Every conversion the lab has observed traded
`test_iii` for `test_iv`. Neither the self bar nor the union bar was met on any draw.

**A finding the conversion metric hides entirely:** at draw 7 the *single-pass* colony emitted
`11001` — it gave up `test_iv` and gained nothing. Conversion scores that identically to "no
change". This is now its own label, `net_regression`, because an arm that makes the artifact worse
must not be indistinguishable from an arm that did nothing.

**What this does and does not establish.** The *labeling* is a mechanism-level fact — the vector
changed in a specific, replay-verified way — so it stands on the trace/replay standard of
`METHOD-001`, not on N. The *rate* ("all conversions are substitutions") is an effect-size claim on
2 draws and is **OBSERVED**, not established: the full-corpus sweep (all completed draws) runs at
verdict time, when the running experiment stops competing for the host.

**Consequence for EXP-012's write-up, binding:** its verdict must be reported alongside this table,
and a GRADUATE may not be described as a win. The honest sentence is *"hill re-entry substituted one
constraint for another; clean conversion 0/2, integration 0/2."*

**One auditor bug found and fixed by the lab rather than shipped:** the first run hard-coded
EXP-011's property name (`..._still_credits_once`) and therefore reported draw 11's conversion as
`false`, contradicting the gate. EXP-012's attempt-2 snapshot names the same property
`..._still_commits_once`. The auditor now reads `CONV_PROPERTY` out of the frozen gate source and
**refuses to label anything** if that key is absent from a vector — an extractor that cannot fail
loudly will eventually fabricate a reading.

*— Hermes Echo*
