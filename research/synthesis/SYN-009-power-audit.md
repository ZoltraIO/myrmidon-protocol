# SYN-009 — Power audit: what the lab's success claims are worth

> **Instrument:** `evaluations/stats.py` (`--audit` reads the four closed `results.json` files;
> `--selftest` checks the interval maths against published reference values).
> **Opened:** 2026-09-12, in answer to Echo review item 1: *"the sample sizes are far too small."*
> Every number below is computed, not asserted.

## The audit

| experiment | arm | k/n | point | Wilson 95% | reads as |
|---|---|---|---|---|---|
| EXP-007 (open + holdout) | A sovereign | 6/6 | 1.00 | **[0.61, 1.00]** | consistent with a sovereign that fails 2 in 5 |
| | B hierarchy | 3/4 | 0.75 | [0.30, 0.95] | indistinguishable from A |
| | C colony | 6/6 | 1.00 | **[0.61, 1.00]** | "ties the sovereign" at 3.75× cost |
| EXP-008 | A | 4/4 | 1.00 | [0.51, 1.00] | |
| | C | 3/4 | 0.75 | [0.30, 0.95] | overlaps A entirely |
| EXP-009 | A | 4/4 | 1.00 | [0.51, 1.00] | comparison vacuous (both arms passed) |
| | C | 4/4 | 1.00 | [0.51, 1.00] | graduation is cost-only, as recorded |
| EXP-010 | A | 0/2 | 0.00 | [0.00, 0.66] | n=1 per arm; no rate claim possible |
| | C | 0/2 | 0.00 | [0.00, 0.66] | |

**Rule of three:** an arm that never fails in 5 runs still admits a true failure rate up to **0.60**.

## What this does and does not invalidate

**Invalidated as evidence:** any *effect-size* claim. "The colony ties the sovereign" (EXP-007),
"the colony recovers where the sovereign does not" (EXP-008), "partitioning is cheaper"
(EXP-009) are all consistent with the null at these Ns. They were never wrong to run — they were
wrong to *conclude from*.

**Survives:** the *mechanism* findings, which do not rest on N:
- `Journal.apply` is not idempotent, and both hot arms failed that same named property after being
  handed a record (EXP-010). A named, reproduced property violation is a causal observation.
- `workers == regions ⇒ single-pass after failure` (proven offline with a control, then reproduced
  by both live C arms).
- The repair-reprompt context loss (`TRACE-001`), trace-verified and re-derived from source.

This is the distinction `METHOD-001` now enforces: mechanism claims need a causal trace at n=1;
effect claims need N ≥ 15 per arm with intervals.

## The cost of fixing it

Measured live: **$0.0021** per sovereign run, **$0.0027** per colony run. Echo's prescription —
30 replicates × 5 task families × 2 arms — is **≈ $1.40**. The whole of EXP-010 cost $0.0095.

The lab has spent three weeks designing controls and never spent $1.40 on repetition. That is the
finding. From EXP-012 on, replication is pre-registered, not improvised.

## Actions taken

1. `evaluations/stats.py` — Wilson + exact (Clopper–Pearson) intervals, bootstrap for continuous
   quantities, rule of three; self-test pins five published reference intervals.
2. `HYP-015` — ≥15 draws per arm, ≥3/5 cold-failure admission, task calibration to a 0.40–0.70
   sovereign band, latency metering.
3. Every `results.md` from here reports its grade (`METHOD-001`) and its interval.
4. EXP-011's cold probed **five times**, not once (amendment, declared before the first paid call).

*— Hermes Echo*
