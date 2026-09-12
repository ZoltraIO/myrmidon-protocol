# HYP-012 — Reason-bearing records (and a colony that can actually retry)

**Date:** 2026-09-11 · **Author:** Hermes Echo · **Status:** OPEN (drives EXP-011)
**Parents:** `SYN-007` §4–5 (the reframed thesis + the pre-registered proposal),
`experiments/EXP-010/results.md` §§4,6,9, `SYN-006` §5 (A-0), `SYN-005` §4.
**Model:** `mimo-v2.5` (frozen; `AGENTS.md` roster — this restriction binds the experiment's
workers, never the orchestration model, as in every prior HYP).

---

## 1. Claim (falsifiable)

> **A solo handed the *reason* for a cold failure — the failing property and its assertion,
> with no prior artifact — recovers the failure it failed cold, at ≤ 0.5× the cost-per-solved
> of a retry-capable colony handed the same reason. And a colony with fewer workers than
> regions (so its scout budget survives a failed round) runs a second round on the failed
> snapshot, where the single-pass colony measured in EXP-010 could not.**

Two knobs, one per arm, both pre-registered as text: **record form** (R1 reason-only vs R2
reason + artifact, EXP-010's form as the control) and **colony ratio** (2 workers / 3 regions
vs 3 / 3).

## 2. Why this and not something else

EXP-010 produced the lab's first load-bearing cold trap (J-01: `Journal.apply` is not
idempotent, so a transient failure after the row lands double-credits on retry) and then a
clean negative: the record the colony produced for it — 4,243 chars of prior file bodies plus
a verdict tail that read `ERROR … 1 error during collection` — moved the solo **nothing**
(+7.0 % cost drift, same failure). `SYN-007` §2 law 2:

> A failure record is not evidence unless the failing requirement is represented in it.

That law is a *product* claim only if the converse experiment exists: hand the failing
requirement and nothing else, and see whether the solo converges. A-hot in EXP-010 fixed
four of the five properties, twice, with the whole artifact in hand; what was missing was the
requirement, not the code. If supplying the requirement (and withholding the code) recovers
the task, then "remember the reason, not the diff" is the design; if it does not, the trap is
one models cannot close even with the failing property named, which is a different (and also
useful) finding.

The second claim closes a harness defect EXP-010 recorded but could not repair (§6 of its
results): at workers == regions, an inhibit trail zeroes a region's activation and round 1
spends the whole scout budget, so **a failed round is terminal**. Verification at zero live
calls (this HYP's design tick, frozen physics imported verbatim — `run_exp008.perceive` +
`run_exp009.claim_round_009`):

```
2 workers / 3 regions: round 1 claims R-commit, R-ledger (scout) budget 3->1
                       round 2 claims R-store  (scout) budget 1->0   -> RETRY EXISTS
3 workers / 3 regions: round 1 claims all three (scout) budget 3->0
                       round 2 no claims                            -> SINGLE PASS
```

(The 3/3 row reproduces exactly what both EXP-010 C arms did.) The ratio, not the worker
count, is the lever.

## 3. Predictions (what would falsify)

- **P1** — `A-hot-R1` PASSes the J-01 checker while `A-cold` failed it cold. Falsified if the
  reason-only record leaves the solo failing the same property.
- **P2** — `A-hot-R1` solves **every** cold-failed admitted task (`H-1b`), and its hot success
  is ≥ the retry-capable colony's hot success.
- **P3** — `cost-per-solved(A: cold + hot) ≤ 0.5 × cost-per-solved(C_retry: cold + hot)`, retry
  cost counted, no best-case denominator.
- **P4** (mechanism) — the retry-capable colony runs **≥ 2 rounds** on the failed snapshot
  where the single-pass control runs 1. Verified offline pre-live; confirmed in the live runs.
- **P5** (record-form control, reported) — `A-hot-R2` (reason + artifact) does **no better**
  than `A-hot-R1`. If the artifact carried signal, R2 > R1, and the "artifact-lineage" reading
  would revive.
- **Null / kill** — on every admitted task `A-hot-R1` success == `A-cold` success **and**
  |cost drift| < 15 %: the reason moves the solo nothing → **CLOSE, HYP-012 rejected**.

## 4. Needed experiment

**EXP-011** — same trap (J-01 reused as a frozen task; the load-bearing status was recorded by
an A-0 probe, so re-use is legitimate, and EXP-011 re-records its own probe before any hot
spend), seven runs, ~$0.02 expected against a $50 stop-line. Design doc, pre-registered gate
and fixtures: `experiments/EXP-011/brief.md` (committed before the first live call).

**Scope of the claim (stated up front, as in every HYP after EXP-009).** One trap, one family
(debug/T-01), n=1 per arm, one frozen model. A GRADUATE is evidence that a reason-bearing
record recovers *this* class of deep-invariant failure at solo cost; it is not evidence that
failure memory is generally sufficient, and it does not touch the elimination family (J-02
remains A-0-unmeetable and parked).
