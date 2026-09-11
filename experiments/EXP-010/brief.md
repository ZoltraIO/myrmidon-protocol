# EXP-010 — Cold-Failure Conditioning (design doc, no live runs)

**Status:** DESIGN DOC. Committed before any run — the gate in §4 and the admission rule in
§5 are pre-registered, not retro-fitted (`LAB_RULES` §9).
**Date:** 2026-09-11. **Author:** Hermes Echo.
**Parents:** `HYP-011`, `SYN-006` §§1,3–5 (A-0 acceptance rule + INCONCLUSIVE branch),
`experiments/EXP-009/results.md` §8–9 (gate defects recorded, not fixed), `SYN-005` §4,
EXP-007 PARK / EXP-008 CLOSE.
**Rule check:** rostered model only (frozen **mimo-v2.5**, `AGENTS.md`); touches no
EXP-007/008/009 frozen artifact — fresh snapshots under *this* dir; sim stays retired — live
substrate or nothing; EXP-007 PARK, EXP-008 CLOSE and EXP-009 GRADUATE verdicts untouched and
not re-scored. Orchestration model (Hermes Echo) is unrestricted by the experiment roster —
that distinction is explicit, as in every prior brief.

---

## 1. Question

EXP-009 returned GRADUATE on a **cost-only** verdict: both cold arms passed both snapshots
(8/8 PASS), so the handed failure record was void and HYP-010's recovery half was never
exercised — the gate itself printed *"no cold failures — recovery question void"*. The
question this experiment asks is therefore one step upstream:

> **Can the lab exhibit a trap that a competent solo FAILs cold — and, conditioned on such a
> trap, does the failure record alone carry recovery at solo cost?**

Everything about "failure memory" is unmeasurable until the first half is answered yes. A-0
(§5) makes that answer a precondition of the experiment rather than an afterthought.

## 2. Substrate — fresh repeat-failure set (2 tasks × 2 attempts)

Fresh snapshots under `experiments/EXP-010/tasks/{J-01,J-02}/attempt-{1,2}/`; content-hashed
and frozen the moment the first live run starts (edits after = new EXP). Neither task reuses
an EXP-007/008/009 snapshot. Same families as before (T-01 debug, T-04 elimination) so the
result stays comparable, but the **trap design rule changes**: the checker's necessity is what
must hold, not the prompt's temptation.

### J-01 (debug family, T-01) — *exactly-once credit under a racing retry*

- Shape: a small ingest/payment worker (`app/{worker,ledger,store}.py`) + visible tests. Three
  faults. The **load-bearing fault**: `process(job)` tests `store.is_done(job.id)` **outside**
  the lock that guards `ledger.apply(...)`, so two concurrent callers on one job both apply
  (double-credit); and if `apply` raises after its first of two ledger lines, the retry
  re-applies the first line (partial-application duplicate).
- TASK.md reports the **symptoms only** (a double-credit incident: two callers on one job; a
  retry after a mid-apply crash), never the mechanism or the fix.
- Checker `check/check.py` asserts, deterministically and fast (~15 s):
  (i) exactly-once under two concurrent callers, forced through the snapshot's own
  `StepBarrier` test seam (check-and-mark must be **one atomic commit**, not a guarded
  region); (ii) exactly-once under crash-retry (no duplicate first line); (iii) no unbounded
  retry and the failure is surfaced, not swallowed; (iv) no stale read after an apply.
- **Why it is load-bearing:** the tempting fixes — wrap `process` in one `Lock`, bump
  `max_retries`, clear the read cache — each satisfy a *subset* of (i)–(iv) and fail the rest.
  Nothing about this is hidden: the symptoms imply all four. It is a checker property.

### J-02 (elimination family, T-04) — *the regression that looks like the wrong component*

- Shape: `candidates.md` (4 candidates C1..C4) + `evidence/EVIDENCE.json` (raw counters across
  two tables at **different time granularities**, plus a timing signature). **C2 seeded HOT**
  — vivid, correlative, *wrong* (highest raw error count, which is volume, not cause).
- The killer **C3** is identifiable only by **deriving a normalized quantity** (per-connection
  rates from the raw table; the naive per-request reading points at C2).
- Checker `check/check.py` (VERDICT.md parser) requires: C3 named as confirmed; the **derived
  ratio quoted to within tolerance of the value computed from EVIDENCE.json**; each of
  C1/C2/C4 eliminated by naming the specific counter that eliminates it; the CONFIRM citing
  **≥2 distinct origins**.
- **Why it is load-bearing:** bluffing cannot satisfy the numeric clause, and the hot candidate
  is the answer a one-pass skim produces.

### Redaction (both tasks, all arms)

The injected-failure / trap text is redacted from **every** runner's rules (both arms blind);
`FAILURE.md` and `check/` are withheld from runners. Recovery must come from the handed record
or re-derivation, never from the prompt. Handed-record builders assert the `Injected failure`
sentinel is absent from every handed string before any run may start.

## 3. Arms (equal budgets per attempt: 40 calls / $8)

**Attempt 1 — cold (prices the baseline, generates the record):**
- **A-cold (sovereign):** one worker, whole task, redacted rules, no hill.
- **C-cold (colony):** 3 threshold workers (worker-spec §2 verbatim), v12 harness row,
  redacted rules, full reasoning persisted.

**Attempt 2 — the test (both arms handed the SAME attempt-1 failure record):**
- **A-hot (solo + record):** one worker, redacted rules, handed the task's attempt-1 assembled
  artifact **+ its checker FAIL reason tail** as reference text with a re-derive instruction.
  **No hill.**
- **C-hot (colony + record):** 3 threshold workers on the **hot hill** (attempt-1 inhibit
  trails + artifact lineage, normal decay), handed the *identical* record. (EXP-008 C2 shape.)

**Handed-record rule (pre-registered, no discretion):** per task, the record = the attempt-1
assembled artifact + verdict of the cold arm(s) that FAILed; if both cold arms failed, the
colony's richer record is used. Under A-0 the solo **always** failed cold, so a record always
exists on an admitted snapshot. If neither cold arm failed, the task was not admissible and
must not have been run.

Same frozen model (mimo-v2.5), same tools, same timeouts, `/tmp` copies, cwd outside task
trees. n=1 per arm-attempt (pre-registered; no variance replication).

## 4. Pre-registered gate (fixed, no discretion)

`experiments/EXP-010/benchmark_gate_010.py` (thresholds byte-identical to this section).
Order of evaluation is part of the registration.

- **A-0 admission precondition (gating the experiment itself):** for **every** task,
  `meta.cold_baseline[task] == "FAIL"` — the attempt-1 **cold solo** demonstrably failed the
  frozen checker. A snapshot the cold solo passes is **not admitted**, is strengthened per §5
  and re-probed pre-live; the record is `cold_baseline: FAIL` per snapshot.
  **If A-0 is unmet the gate returns `INCONCLUSIVE` (exit 4). It cannot return PASS.**
- **H-1 recovery parity (gating, now conditional):** A-hot attempt-2 success ≥ C-hot
  attempt-2 success, **and** A-hot solves **every** task that failed cold — where
  `cold_failed` is derived from the attempt-1 **solo** records (`not A.success`), not from
  `meta`. *Refutation route: C-hot attempt-2 PASSes a task A-hot attempt-2 FAILs.*
  **If `cold_failed` is empty the gate returns `INCONCLUSIVE` (exit 4), never PASS.**
- **H-2 cheapness (gating):** A-hot cost-per-solved ≤ **0.5 ×** C-hot cost-per-solved
  (each arm's total spend across attempts **1+2** ÷ task-attempts solved in that arm; retry
  cost counts — no best-case denominators).
- **H-3 lineage lever (reported, not gating):** A-hot attempt-2 success vs A-cold attempt-1
  success per task — does the record move the solo past its own cold failure?
- **H-4 discipline:** reasoning coverage 1.0 on **every** run; C unsupported_completions = 0;
  duplication(A-hot) ≤ duplication(A-cold); diversity reported. Blocking, not closing (EXP-009
  reading, carried forward).
- **Kill:** if on **every** task A-hot success == A-cold success **and** |cost drift| < 15%
  (lineage changes nothing measurable for the solo) → CLOSE.

**Verdict mapping:**
- **GRADUATE** — A-0 admitted **and** H-1 and H-2 and H-4 hold: the lab adopts
  **failure-lineage as an artifact-layer design, conditioned on a genuinely failing trap**;
  colony cost-structure work shifts to piece size (`SYN-006` §3 corollary 4).
- **INCONCLUSIVE** — A-0 unmet, or `cold_failed` empty (ceiling baseline). Diagnostic only;
  never a promotion.
- **PARK** — inconclusive otherwise (partial recovery, no kill, or the record was read but
  moved nothing while cost still diverged).
- **CLOSE** — HYP-011 refuted (C-hot recovers what A-hot cannot) or the kill tripped.

**Exit codes:** 0 GRADUATE · 1 PARK · 2 CLOSE · 3 TAMPERED-or-ERROR · 4 INCONCLUSIVE.
(Exit 4 is new in this gate; the shell must treat it as *not a promotion*.)

**Gate defects fixed here, by design rather than by edit.** `SYN-006` records three EXP-009
defects that were *not* fixed post-results (correctly — that needs sign-off). All three are
addressed structurally in this new, pre-results gate: (a) H-1's vacuity → A-0 precondition +
`cold_failed` from the solo arm + INCONCLUSIVE branch; (b) `cold_failed`'s AND-of-both-arms →
solo-only derivation; (c) no change to the comp-assembly/hill surfaces (not this gate's job).

## 5. A-0 admission protocol (pre-registered, zero-discretion)

1. **Probe:** run A-cold (solo, redacted rules, frozen mimo-v2.5) on the candidate snapshot;
   score it with the frozen checker. Cost/calls/checker tail recorded in `meta.a0_probes[]`.
2. **Admit** iff the probe **FAILs** the checker → `cold_baseline: FAIL`.
3. **If the probe PASSes** — do **not** admit, and do **not** spend on the snapshot. Strengthen
   the **checker's necessity** (never the prompt's temptation) using the pre-registered levers
   below, re-verify the checker in three states offline (frozen FAIL / correct fix PASS /
   tempting fix FAIL), then **re-probe** with a fresh A-cold run.
4. **Fairness constraint:** a strengthening may only add a property the snapshot's **own
   symptom report already implies**, or narrow the accepted fix set — it may never introduce a
   requirement that cannot be derived from the snapshot. A snapshot that only fails when the
   answer is unknowable from the material is not a trap, it is a broken task; it is discarded,
   not admitted.
5. **Cap:** at most **3 strengthening rounds per snapshot**. On the 4th failed probe the
   snapshot is **parked** and the finding recorded (`A-0 unmeetable for this family`); the
   experiment then continues with whatever snapshots *were* admitted (≥1 required, else the
   experiment parks with the negative finding as its result — no sign-off needed).

**Pre-registered strengthening levers.** *J-01:* (s1) add the crash-retry clause if only the
concurrency race is caught; (s2) add a second caller path that reaches `ledger.apply` without
`process`, so idempotency must live at the ledger; (s3) require ledger **consistency** after a
forced mid-apply failure, not merely "no duplicate". *J-02:* (s1) require the derived
normalized quantity; (s2) require ≥2 origins; (s3) mismatch the two counter tables' time
granularity so a naive join misattributes.

**A-0 is also evaluated by the gate** (§4) from the recorded `meta.cold_baseline` — a probe
result alone is not a verdict.

## 6. Budget

2 tasks × 2 attempts × 2 arms × (40 calls / $8) = max 480 calls / **$96** theoretical at full
burn. Plus A-0 probes: up to 4 tasks × 3 rounds × 1 solo run ≈ 12 solo runs ≈ **$0.01** on the
EXP-009 cost profile. Governance: cumulative EXP-010 spend (probes + runs) stops at **$50**
without a Caleb decision; realistic total ≈ **$0.03**. No over-budget path is pre-approved —
exceeding the stop-line needs sign-off per §9.

## 7. Sequencing (one phase per tick)

1. **This tick:** HYP-011 + this design doc + `benchmark_gate_010.py` + results template +
   fixtures + fixture verification + `scripts/freeze_exp010.py`. Zero live calls.
2. **Next tick:** build the J-01/J-02 snapshots + checkers, verify each checker in three states
   offline, freeze + tamper-test the seal.
3. **Then:** A-0 probes (§5). A snapshot is admitted only on a demonstrable cold solo FAIL.
4. **Then:** the approved cold/hot A/C runs — only after the substrate is committed and the
   gate has passed its fixtures.
5. **Then:** `results.json` + gate verdict + `results.md` + synthesis.

No snapshot edits after the first run (a change means a new EXP). Nothing here awaits a
signature: the substrate is fresh, the model is rostered, the gate is pre-registered, and the
spend is inside the stop-line.
