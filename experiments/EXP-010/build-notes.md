# EXP-010 — implementation readings (design/gate tick, no live runs)

**Date:** 2026-09-11 · **Author:** Hermes Echo · **Spend this tick:** $0.00 (zero live calls).

Scope of this tick (brief §7 step 1): HYP-011, this design doc, the pre-registered gate, the
results template, the fixture set, the fixture verifier, and the freeze hasher. **No snapshots
and no checkers yet** (next tick), and **no live call of any kind**. Every reading below was
needed because the brief was ambiguous somewhere and the code had to pick a reading; **no
threshold in brief §4 was changed and the brief was not edited.** The same discipline as
EXP-009 `build-notes.md`.

---

## 1. What the code had to read, and how it read it

| # | Ambiguity | Reading taken | Why |
|---|---|---|---|
| 1 | How A-0 is checked by the gate | `meta.cold_baseline[task] == "FAIL"` required for every task, checked **before** any pass/fail maths; unmet → `INCONCLUSIVE` (exit 4) | `SYN-006` §5: the acceptance rule is a *precondition*, not a threshold. A missing object is a **schema error** (exit 3), a present non-FAIL value is **INCONCLUSIVE** — the two are different failures and must not be conflated. |
| 2 | What `cold_failed` means | Derived from the attempt-1 **solo** records only (`not A.success`), never from `meta` | Fixes EXP-009 defect (b) post-hoc-by-design (the AND-of-both-arms version would call a task "cold-failed" on a colony-only failure). If `meta` and the records disagree, the **records** win and the gate returns INCONCLUSIVE — a recorded probe is not a verdict. |
| 3 | Vacuity of H-1 under a ceiling baseline | When `cold_failed` is empty, H-1 is emitted as **FAIL, reason `recovery question VOID`**, then `INCONCLUSIVE` (exit 4). The gate can never print `VERDICT: PASS` (there is no such verdict at all) | `SYN-006` §5. EXP-009 printed `[PASS] H-1 … recovery question void`, which is honest but readable as a pass; the new gate holds the line explicitly. |
| 4 | The handed record's content | The attempt-1 **assembled artifact + the checker's FAIL reason tail**, sentinel-asserted clean | EXP-008's precedent (prior VERDICT + its FAIL string, which named the missing line). Without the reason tail the record is uninformative and attempt 2 degenerates into the fresh-retry baseline `SYN-005` §4 already measured. The **trap text** is still redacted — the record carries the symptom, never the injected-failure text. |
| 5 | H-4's force | Blocking, not closing (can withhold GRADUATE, cannot force CLOSE) | Carried forward from EXP-009; identical to its verified reading. |
| 6 | Where A-0 sits in the evaluation order | Seal → A-0 → ceiling route → H-1 → H-2 → H-4 → kill/refutation | Order is part of the registration: a ceiling run must be stopped before the maths can flatter it. |
| 7 | Cost semantics | Each arm's total spend over attempts **1+2** ÷ solved task-attempts in that arm; retry cost counts | Byte-identical to brief §4 / EXP-008 G-2c / EXP-009 H-2. Under A-0 every arm carries one failed cold attempt, which is the point ("no best-case denominators"). |
| 8 | Duplicate tasks in the substrate | Task ids are `J-01`/`J-02`; gate clauses stay `H-1..H-4` | EXP-009's `G-0*` ids collided visually with gate labels in prose; `J-*` avoids it. |
| 9 | The J-01 concurrency seam | TASK-visible `app/store.py` exposes a `StepBarrier` hook the existing tests already use; the checker drives the dangerous interleave deterministically through it | A deterministic interleave is what makes the checker *fast and non-flaky* while still requiring real reasoning about the check-then-act ordering. No wall-clock sleeps in the checker. |
| 10 | Fairness of strengthening | A strengthening may only add a property the snapshot's **own symptom report implies**, or narrow the accepted fix set; capped at **3 rounds/snapshot**, then the snapshot is parked and the negative result recorded | Without a fairness constraint, "strengthening" degenerates into hiding requirements; without a cap it degenerates into unbounded spend. Both are pre-registered in brief §5. |

## 2. Pre-registered verdict surface (pinned)

Exit codes: **0** GRADUATE · **1** PARK · **2** CLOSE · **3** TAMPERED-or-ERROR ·
**4** INCONCLUSIVE *(new; not a promotion — wrappers must treat it as diagnostic)*.

Seven fixtures were written **before any run** and every branch is pinned by
`scripts/check_gate_010_fixtures.py` (zero live calls):

| fixture | branch | expected | observed |
|---|---|---|---|
| `results_fixture_graduate.json` | A-0 ok, H-1/H-2/H-4 hold, kill clear | GRADUATE | GRADUATE ✓ |
| `results_fixture_park_no_recovery.json` | record read, nobody recovers, cost diverges (kill clear) | PARK | PARK ✓ |
| `results_fixture_close_kill.json` | A-hot ≈ A-cold on every task (success + cost within 15%) | CLOSE | CLOSE (KILL TRIPPED, 4.2% / 5.0%) ✓ |
| `results_fixture_close_refute.json` | C-hot recovers J-02, A-hot does not | CLOSE | CLOSE (REFUTED ['J-02']) ✓ |
| `results_fixture_inconclusive_a0.json` | one snapshot never shown to fail a cold solo | INCONCLUSIVE | INCONCLUSIVE (exit 4) ✓ |
| `results_fixture_inconclusive_ceiling.json` | meta says FAIL, the records show the solo passed | INCONCLUSIVE | INCONCLUSIVE (exit 4; H-1 held at FAIL/void) ✓ |
| `results_fixture_error_schema.json` | `meta.cold_baseline` absent | exit 3 | exit 3 ✓ |

Graduate fixture arithmetic, shown once so the bar is auditable: A cost-per-solved
$0.002100 (4 records, 2 solved) vs 0.5 × C $0.002733 (4 records, 3 solved; A/C = 0.38×).

**The seal wrapper is not fixture-tested this tick** — it needs `tasks/FREEZE.json`, which does
not exist until the snapshots are built. It is exercised by the tamper test in the build tick
(one byte appended to a frozen file → exit 3, no verdict; restored → INTACT). The gate already
refuses cleanly with no substrate (`ERROR: no results file … (live runs not done yet?)`, exit 3),
verified this tick.

## 3. Protection added to the freeze hasher

`scripts/freeze_exp010.py` **refuses to seal** a snapshot directory that is missing or has 0
files (verified this tick: `REFUSING TO FREEZE: snapshot dir missing: tasks/J-01/attempt-1`,
exit 1). A seal over nothing would have been worse than no seal: the gate would have called
`SEAL CHECK: INTACT` on an experiment with no frozen substrate.

## 4. What was NOT done (recorded, not silently dropped)

- **No snapshots, no checkers, no runner.** Next tick (brief §7 step 2), then A-0 probes (§5).
- **No live calls, no smoke call, $0.00 spent.** The lane is not touched until the substrate is
  committed and the gate has passed its fixtures.
- **No tuning passes, no frozen-artifact touches.** EXP-007/008/009 seals were not read beyond
  `git status`; no verdict was re-scored; EXP-009's GRADUATE stands as a cost-only verdict.
- **No gate-math edits to EXP-009.** Its three recorded defects are answered structurally in
  *this new, pre-results* gate (A-0 precondition, solo-only `cold_failed`, explicit
  INCONCLUSIVE), which is the only route `LAB_RULES` §9 allows.
- **No provider/model/key changes.** Frozen `mimo-v2.5` (rostered) is named in the brief; the
  orchestration model distinction is stated in the brief header as in every prior brief.

## 5. Next action

Build `experiments/EXP-010/tasks/{J-01,J-02}/attempt-{1,2}/` + `check/check.py` per brief §2,
verify each checker in three states (frozen FAIL / correct fix PASS / tempting fix FAIL), freeze
with `scripts/freeze_exp010.py`, tamper-test the seal, commit. Then A-0 probes on A-cold; a
snapshot is admitted only on a demonstrable cold FAIL.
