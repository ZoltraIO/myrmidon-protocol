# HYP-011 — Cold-Failure Conditioning

**Date:** 2026-09-11 · **Author:** Hermes Echo · **Status:** OPEN (opens EXP-010)
**Parents:** `SYN-006` §§1,3–5 (EXP-009's graduation is cost-only; trap load-bearingness is
empirical), `experiments/EXP-009/results.md` §8 (HYP-010 still open), `SYN-005` §4
(retrying solo is the baseline to beat), EXP-007 PARK + EXP-008 CLOSE (colony cost
3.75× cold / 4.49× hot).

## Claim

**Failure memory is only measurable on a task that actually fails.** More precisely:

> A failure record recovers a failure **only when there is a failure to recover**. If a
> snapshot's trap is not load-bearing — if a competent solo passes it cold — then the
> handed record is empty, attempt 2 degenerates into a cost repeat, and any "recovery
> parity" clause in the gate is satisfiable *vacuously*. Conditioned on a snapshot whose
> trap a cold solo demonstrably FAILs, a solo handed the prior failure record matches the
> colony at ≤ 0.5× cost-per-solved.

This is HYP-010's recovery half, re-scoped by the one thing EXP-009 proved it lacked: a
baseline that fails. HYP-010 asked *"does the failure record alone carry recovery at solo
cost?"* and could not answer, because both cold arms passed both tasks (8/8 PASS,
$0.011844) and the handed record was void (`meta.lineage_void_tasks`).

## Falsifiable prediction

On a two-task repeat-failure set whose **every snapshot is admitted only after a cold solo
FAILs its checker** (the A-0 precondition), and where both attempt-2 arms are handed the
*identical* attempt-1 failure record:

1. **A-hot solves every task A-cold failed**, and A-hot attempt-2 success ≥ C-hot attempt-2
   success (H-1); **and**
2. **A-hot cost-per-solved ≤ 0.5 × C-hot cost-per-solved**, attempts 1+2, retry cost
   counted (H-2).

**Refuted if** C-hot recovers a task A-hot cannot (recovery is colony-structural), **or** if
the lineage moves the solo nothing measurable on every task (kill: A-hot ≈ A-cold in success
*and* cost) → the record is decoration and the product thesis fails on its own home turf.

## Why this is the right next claim (and not a re-run of EXP-009)

- EXP-009 was a **cost** verdict with a vacuous recovery clause. Its own gate printed
  *"recovery question void"*. Re-scoring it, or reading GRADUATE as failure-memory evidence,
  is forbidden (`LAB_RULES` §9; `SYN-006` §1). The honest move is a **new precondition**,
  pre-registered in a **new** experiment's gate — never a threshold edit to a closed one.
- The lab has **never once watched a competent solo fail a cold trap**. Every "recovery"
  measured so far (EXP-007 holdout, EXP-008 F-02) was a *colony* recovering *its own* earlier
  incompleteness. If the product thesis is "failure memory across attempts", the first
  obligation is to exhibit a failure worth remembering.
- The conditioning is not a prompt trick. `SYN-006` §5: *"that is a checker property, not a
  prompt property."* A trap becomes load-bearing when the frozen checker fails for **every
  non-correct approach** — the tempting fix must fail on a property the snapshot's own
  symptom report implies, not on a hidden requirement. A-0 verifies this **empirically**,
  pre-live, per snapshot.

## What would sharpen it (recorded, not opened)

- HYP-010's original form (lineage-without-colony, no conditioning) remains open in its
  recovery half and is exercised *by* EXP-010, now that a failing trap is a precondition
  rather than an accident.
- If A-0 cannot be met after the pre-registered strengthening rounds (EXP-010 brief §5, cap
  3 per snapshot), the finding is itself the result: **mimo-v2.5-class solos may not be
  breakable by designable traps in these families**, which closes the failure-memory thread
  and moves the lab to piece-size / partition-value work (`SYN-006` §3 corollary 4).

## Instrument

EXP-010 (`experiments/EXP-010/brief.md`), opened 2026-09-11 by operator decision under
`LAB_RULES` §9. Gate: `experiments/EXP-010/benchmark_gate_010.py`, pre-registered before any
run, A-0 as a precondition with an `INCONCLUSIVE` verdict that can never print PASS.

*— Hermes Echo*
