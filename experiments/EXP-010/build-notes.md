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

---

# EXP-010 — implementation readings (phase-2 build: snapshots + checkers, no live runs)

**Date:** 2026-09-11 · **Author:** Hermes Echo · **Spend this tick:** $0.00 (zero live calls).
Scope: brief §7 step 2. No gate threshold was changed, `brief.md` was not edited, and no frozen
artifact was read or re-scored. Same discipline as the design tick above and EXP-009's
`build-notes.md`.

## 6. What exists after this build

- `tasks/J-01/attempt-{1,2}` — debug family (T-01). Exactly-once credit: a done-check outside the
  ledger's critical section, a non-idempotent credit row, a stale done-flag read, and a swallowed
  failure. attempt-2 is the same four shapes re-skinned (`store/ledger/worker` →
  `registry/journal/ingestor`).
- `tasks/J-02/attempt-{1,2}` — elimination family (T-04). C2 (`retry-ingress`) is seeded HOT on the
  **raw** count; the killer C3 (`session-layer`) is reachable only by deriving failures per 1,000
  connections from two counter tables bucketed differently. Main rule: the survivor must be the
  derived argmax **and** its `RATE:` must match the derived value within ±0.5.
- `tasks/FREEZE.json` — seal over **30** authored files / 4 snapshots.
- `scripts/verify_exp010_checkers.py` — offline three-state (+ tempting variants) verifier.
- `scripts/_exp010_counters_attempt-{1,2}.json` — the generated counter tables the two
  `EVIDENCE.json` files were built from (provenance; `rm` is deny-ruled in this harness, so they are
  kept and documented rather than deleted).

## 7. Readings the code had to take (no threshold touched)

1. **The decisive spec lives in `check/`, not `tests/`.** The runner's file-application path can
   only write the `app/` files named in `REGIONS.json`, and `check/` is withheld from every arm — so
   the spec cannot be edited by the thing it grades. `tests/` carries the same five properties as a
   visible courtesy suite, so nothing the checker asserts is hidden from the model. This is the
   EXP-009 checker pattern with the integrity hole closed.
2. **J-01's `StepBarrier` fires on a cache hit too.** The seam sits inside `is_done()` after the
   cache lookup, so under the frozen bug *both* callers observe "not done yet" and the double credit
   is deterministic with **zero wall-clock sleeps**. `arrive()` returns on the timeout when a caller
   arrives alone, so the seam cannot deadlock a correct fix (the fix's second caller reaches the
   seam only after the first has released the critical section).
3. **J-01's crash-retry clause is exercised two independent ways**, neither removable by the model:
   (a) a permanently-rejected audit/receipt code — validation has to precede mutation, so the frozen
   order leaves a partial row *and* the retry adds another; (b) a transient failure injected by a
   ledger/journal subclass the checker owns, whose `apply`/`commit` calls `super()` first — so the
   app's own semantics run, and a ledger that is not idempotent duplicates while an idempotent one
   does not. This is `SYN-006` §5's "the retry path delivers exactly once", and it is why
   "add an outer lock" fails here.
4. **Clause (iii) is probed under a bounded thread.** A permanently failing ledger must be surfaced
   as a raise, within `max_attempts`, and the call must return within 5 s. That is what fails the
   "bump `max_attempts`" tempting fix (it neither raises nor terminates in bounds).
5. **J-02's RATE is derived by the checker, never hardcoded.** It sums both counter tables
   (`counters.components[*].connections` and `[*].errors`), divides, and takes the argmax; the
   quoted number appears nowhere in the handed material. Separation is wide (attempt-1: 2.0 / 2.4 /
   11.0 / **30.2**; attempt-2: 2.0 / 2.4 / 11.1 / **32.5**), so ±0.5 cannot admit a rival.
6. **The two counter tables are bucketed differently** (attempt-1: connections 2 h × 6, errors
   30 min × 24; attempt-2: connections 1 h × 12, errors 15 min × 48) and cover the same window, so
   the derivation requires summing each table and the naive per-bucket join misattributes. That is
   `SYN-006` §5 lever (s3) applied at build time — all three named J-02 levers (derived quantity,
   ≥2 origins, granularity mismatch) are in from the start, so an A-0 strengthening round for J-02
   has little room left and would likely end in the pre-registered park.
7. **Freeze hygiene.** `.hypothesis/` is a pytest artifact, not substrate — running a checker
   in place creates it. It is new in `EXCLUDE_DIRS` (freeze hasher) and in `.gitignore`. This is an
   *exclusion rule*, not verdict math, and no results exist; the authored content is byte-identical
   to what the prior freeze sealed minus that directory. Mirrored nowhere else: EXP-007/008/009
   seals are untouched.
8. **`--verify` is the only seal reader that writes nothing**, so it is what the tamper test uses
   for the "restored" leg; the gate's own `SEAL CHECK` needs a results file to reach the seal test,
   so the fixtures supply one.

## 8. Verification performed this tick (all offline, $0.00)

- `scripts/verify_exp010_checkers.py` — **20 checker states + redaction, all green**:
  each J-01 snapshot FAILs frozen, PASSes the reference fix, and FAILs all three tempting families
  (lock-only / bump-retries / cache-clear-only); each J-02 snapshot FAILs with no verdict, PASSes a
  correct verdict, and FAILs a herded-onto-C2 verdict, a wrong-RATE verdict and a thin-CONFIRM
  verdict. Frozen-checker determinism: J-01 FAILs in <1 s of pytest time (no sleeps, no flake).
- Redaction: all 4 `TASK.md` carry the `- Injected failure:` sentinel, `redact_trap` removes it
  cleanly, and no handed material (`candidates.md` / `EVIDENCE.json` / `REGIONS.json`) contains it.
- `scripts/check_gate_010_fixtures.py` — 7/7 fixtures still match after this build.
- Tamper test: one byte appended to a frozen `TASK.md` → gate `SEAL CHECK: TAMPERED`, exit 3, **no
  verdict**; byte-exact restore → `INTACT`, exit 0, `VERDICT: GRADUATE` on the graduate fixture.

## 9. What was NOT done (recorded, not silently dropped)

- **No runner, no A-0 probe, no live call, $0.00.** The A-0 probes (§5) are the next tick's work and
  they are the first spend of this experiment; they must not run before this substrate is committed
  and the gate has passed its fixtures, which is now true.
- **No snapshot edits after the freeze.** A change from here means a new EXP number, by the seal.
- **No tuning passes, no frozen-artifact touches, no re-scoring.** EXP-007 PARK / EXP-008 CLOSE /
  EXP-009 GRADUATE stand as recorded; EXP-009's three gate defects remain answered structurally in
  this pre-results gate, never by editing a closed one.
- **No provider/model/key change.** Frozen `mimo-v2.5` (rostered) named in the brief; the
  orchestration-model distinction is stated in the brief header.

