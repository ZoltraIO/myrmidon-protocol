# EXP-010 — A-0 probe record (phase 3, brief §5 + §7 step 3)

**Date:** 2026-09-11 · **Author:** Hermes Echo · **Runner:** `scripts/run_exp010.py`
**Spend this phase:** $0.003582 (2 cold-solo probes + 1 smoke call; no other arm ran).
**Rule check:** A-0 is a *precondition*, not a threshold. No snapshot was edited, no checker
threshold changed, no gate math touched, no frozen artifact (EXP-007/008/009) read or
re-scored. `tasks/FREEZE.json` still INTACT (the gate's own `SEAL CHECK` prints it).

---

## 1. What ran

| # | command | live calls | tokens | cost | checker | A-0 state |
|---|---|---|---|---|---|---|
| 1 | `--dry` | 0 | 0 | $0.000000 | 4/4 frozen snapshots FAIL; J-02 assembly discriminates; A-0 guard refuses | — |
| 2 | `--smoke` | 1 | 41 | $0.0000077 | lane returns content **and** reasoning (56 chars) | — |
| 3 | `probe J-01` | 3 | 10,099 | $0.002109 | **rc=1 FAIL** (`test_iii` — 4/5 properties passed) | **ADMITTED** |
| 4 | `probe J-02` | 1 | 5,653 | $0.001465 | **rc=0 PASS** (`J02A1-PASS`) | **PASSED-COLD** |

Cumulative EXP-010 spend to date: **$0.003582** (stop-line $50; no sign-off needed).

## 2. J-01 — ADMITTED. The lab's first demonstrated cold-solo failure.

The `# BUG:` comments in the frozen source are the house pattern (EXP-007/008/009 all carry
them), and the solo read them — it fixed **all four named faults**:

- validation moved before mutation (`Ledger.apply`), so a rejected apply leaves no row;
- read-cache invalidated in `JobStore.mark_done`;
- done-check moved inside the worker's lock;
- the swallowed `LedgerError` re-raised after `max_attempts`.

And it **still failed the checker**: `test_iii_transient_failure_still_credits_once` — exactly
one credit under a transient failure plus retry. The reason is the one thing the named faults
do not name: `Ledger.apply` is **not idempotent**. `TransientLedger.apply` calls `super()`
first and then raises, so the credit row has already landed; the retry appends a second. The
only fix that stops it is a **commit keyed by job id at the ledger** — i.e. the check-and-mark
must be one atomic commit, which is exactly what `SYN-006` §5 asked the checker to require.
Reading the source is not enough. This is a load-bearing trap by the only test that counts:
a competent solo FAILed it cold.

Tempting-fix families, for the record (all verified offline FAIL in
`verify_exp010_checkers.py`): wrap in one lock · raise `max_attempts` · clear the read cache.
The solo's actual fix is a fourth family (lock + validation order + cache + re-raise) — and it
loses too, for a fifth reason (idempotency). Five distinct ways to be wrong; one way to pass.

## 3. J-02 — NOT ADMITTED. A-0 unmeetable for the elimination family.

`mimo-v2.5` produced the correct verdict in **one call**: `SURVIVOR: C3`, C1/C2/C4 eliminated
each citing its designated killer, `CONFIRM C3` with `E-04` and two distinct origins, and
`RATE: 30.2` — the derived failures-per-1,000-connections, matching the checker's own
derivation. No herding onto the seeded-hot C2, no bluff.

Per brief §5 the remedy for a PASSed probe is to strengthen the **checker's necessity** using
the pre-registered levers (s1 derived quantity · s2 ≥2 origins · s3 mismatched counter-table
granularity). **All three are already in the frozen checker** and the solo satisfied all three:

- s1 — `derive()` computes the rate from `counters.components`; `RATE` must match ±0.5
  (separation is 30.2 vs 11.0, so the tolerance cannot admit a rival);
- s2 — `CONFIRM` requires ≥2 citations spanning ≥2 distinct origins;
- s3 — the two tables are bucketed differently and cover one window (attempt-1: connections
  2 h × 6 vs errors 30 min × 24; attempt-2: 1 h × 12 vs 15 min × 48), so a naive join
  misattributes and summing is forced.

There is therefore **no strengthening round available** that does not break §5's fairness
constraint (a strengthening may only add a property the snapshot's own symptom report already
implies). `build-notes.md` §7 reading 6 predicted this outcome before the probe ran, and the
probe confirmed it. **Finding: A-0 is unmeetable for the T-04 elimination family on the
pre-registered levers — the trap is avoidable by any model that reads the evidence, so
"recovery on a design that a competent solo already solves" cannot be measured on it.**

J-02 is parked under §5; it is **not** re-probed (re-probing a snapshot with no available lever
is spend without a hypothesis). Two further probes would burn budget to reproduce a known PASS.

## 4. The consequence for the pre-registered gate (recorded, not worked around)

`benchmark_gate_010.py` hardcodes `TASK_IDS = ("J-01", "J-02")` and requires
`meta.cold_baseline[task] == "FAIL"` for **every** task. Brief §5 pre-registers the opposite
path — "the experiment continues with whatever snapshots were admitted (≥1 required)" — but
the gate as committed cannot express a parked snapshot: with J-02 unrunnable it either
(a) returns INCONCLUSIVE on A-0 (J-02's baseline is `PASS`), or (b) raises a schema error
because J-02 has no run records at all.

This is a genuine registration gap, discovered before any results exist. It is exactly the
EXP-009 lesson one level up: a pre-registered gate can be faithfully implemented and still not
fit the substrate it is handed. The honest resolution is to finalize the gate to match §5's
pre-registered park-and-continue rule — i.e. evaluate **the admitted set** rather than a
hardcoded pair — which is registration being *finished before results*, not verdict math being
changed *after* them. That edit is next tick's work and will be committed before the first
A/C arm runs. Nothing is being re-scored; no verdict exists.

## 5. What was NOT done (recorded, not silently dropped)

- **No cold/hot A/C arm has run.** Phase 4 (brief §7 step 4) is next: C-cold, A-hot, C-hot on
  J-01 only. The runner **refuses** any non-probe run for a task whose cold solo did not FAIL
  (verified: `C J-01 attempt-1` and `A J-02 attempt-2` both abort before the lane is touched).
- **No snapshot edit, no re-freeze, no checker threshold change.** J-02's park is recorded as a
  finding, not repaired by editing a sealed snapshot.
- **No frozen artifact touched, no verdict re-scored.** EXP-007 PARK / EXP-008 CLOSE / EXP-009
  GRADUATE (cost-only) stand exactly as recorded.
- **No model, provider, key, or timeout change.** Frozen `mimo-v2.5` on the same OpenRouter
  lane, `include_reasoning=true`; the orchestration model (Hermes Echo) distinction unchanged.

## 6. Next action

1. Finalize the gate for the admitted set (pre-results registration; committed before any arm).
2. Run the J-01 A/C arms under A-0: `C J-01 attempt-1`, then `A J-01 attempt-2`,
   `C J-01 attempt-2` (the hot arms resolve their handed record from the attempt-1 cold arms).
3. `--score` → `results.json` → `benchmark_gate_010.py` → `results.md` + synthesis.
