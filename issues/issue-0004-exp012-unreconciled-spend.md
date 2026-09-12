# EXP-012 stop-line excludes paid attempts that died before trajectory write

**Severity:** High (budget control)

**Scope:** `scripts/run_exp012.py:179-190` and `1178-1206`, phase-A counters and admission receipt

## Problem

The first cold draw had a paid attempt that failed before writing a trajectory. The lab log
honestly names roughly `$0.0014` of unrecovered spend, but `cumulative_spend()` sums only costs
found in completed trajectory files. The five counters and `a0_admission.json` therefore report
`$0.011529`, while the actual phase-A spend is higher. A later dead attempt would not move the
machine's `$1.40` stop-line and could permit overspend.

## Evidence

`counters/A_cold-draw01.json` records `attempts: 2` but only the final trajectory's `$0.001409`.
The phase log records the earlier paid, trajectory-less attempt separately. Summing all five
counter/trajectory costs still yields exactly `$0.011529`; no field reconciles the missing call.

## Expected and fix

Every provider response must land in an append-only spend ledger before the run can be retried,
or a started counter with unknown spend must conservatively block further live runs until
reconciled. `cumulative_spend()` and the stop-line check must read that ledger, and the final
results must report recorded plus unreconciled spend separately. Do not silently fold the missing
amount into a trajectory's cost.

---

## Resolution — 2026-09-12 tick (amendment-001), $0.00

**FIXED.** `experiments/EXP-012/spend_ledger.jsonl` is append-only. `run_arm()` announces every
attempt (`attempt_started`, with arm/draw/attempt/model/lane/spent-before) **before the lane key
is read**, and closes it (`attempt_finished`, with the record's cost, calls, exit and trajectory)
when the record lands. `unreconciled_block()` refuses any live run while an announced attempt has
no recorded cost, naming how to close it
(`--reconcile-spend <usd> --note "…"`). `cumulative_spend()` — what the stop-line reads — is
recorded + reconciled from the ledger; `--spend` reports recorded, reconciled, raw `usage.cost`
and unreconciled count separately, and flags any disagreement. `--score` writes
`recorded_spend_usd`, `reconciled_spend_usd` and `unreconciled_open_attempts` into the record.

**The historical gap was reconciled, not smoothed:** the ledger was backfilled from the five
completed records ($0.011529, equal to their own `record_012.cost_usd` and to their raw
`usage.cost`), and draw 1's dead attempt is its own `reconciled` line at **$0.003771** — the
largest observed cold-solo cost, used as a conservative upper bound (the journal's ~$0.0014 is an
estimate; no trajectory was inflated). Effective spend **$0.015300 = 1.09 %** of the $1.40
stop-line; unreconciled attempts **0**.

Regression ($0.00): `--dry` check 5c (ledger ↔ records reconciliation) and check 5d (the block
truth table: an announced attempt blocks, a closed one does not, reconciliation unblocks).
