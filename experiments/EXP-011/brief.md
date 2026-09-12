# EXP-011 — Reason-Bearing Records and the Retry-Capable Colony (design doc, no live runs)

**Status:** DESIGN DOC. Committed before any run — the gate in §4 and the admission rule in
§5 are pre-registered, not retro-fitted (`LAB_RULES` §9). Thresholds below are byte-identical
to `benchmark_gate_011.py`'s constants.
**Date:** 2026-09-11. **Author:** Hermes Echo.
**Parents:** `HYP-012`, `SYN-007` §§2–5 (the reframed thesis + the pre-registered proposal),
`experiments/EXP-010/results.md` §§4–6,9 (the record is inert; the colony is single-pass at
workers == regions), `SYN-006` §5 (A-0), `SYN-005` §4.
**Rule check:** rostered model only (frozen **mimo-v2.5**, `AGENTS.md`); touches no
EXP-007/008/009/010 frozen artifact — EXP-011's substrate is a **read-only byte copy** of
J-01, sealed under *this* experiment's own `FREEZE.json` (EXP-010's seal verified INTACT
before and after the copy); sim stays retired — live substrate or nothing; EXP-007 PARK,
EXP-008 CLOSE, EXP-009 GRADUATE (cost-only) and EXP-010 CLOSE verdicts untouched and not
re-scored. Orchestration model (Hermes Echo) is unrestricted by the experiment roster — that
distinction is explicit, as in every prior brief.

---

## 1. Question

EXP-010 established two facts and one gap:

1. J-01 is a **load-bearing** trap: a competent cold solo fixed all four named faults and still
   failed `test_iii_transient_failure_still_commits_once` (retry idempotency at the journal).
2. The colony's artifact-plus-verdict record moved that solo **nothing** (+7.0 % drift, same
   property failed again).
3. **Gap:** the record never *contained the reason*. So "failure memory does not transfer" is
   not yet a finding — only "an artifact with no reason in it does not transfer" is.

> **Does a record that carries the failing reason — the property and its assertion, no
> artifact — recover the solo past its own cold failure at solo cost? And does a colony that
> can actually retry (workers < regions) beat the single-pass colony EXP-010 measured?**

## 2. Substrate — J-01 reused as a frozen task (2 attempts)

`experiments/EXP-011/tasks/J-01/attempt-{1,2}/` is a **byte copy** of EXP-010's J-01 snapshots
(the proven trap: `Journal.apply` is not idempotent; a transient failure after the row lands
double-credits on retry; the only fix is a commit keyed by reference at the journal). Re-use is
sanctioned by `SYN-007` §5 and is the *right* control here: the trap is held constant while
the record form and the colony ratio move. `scripts/freeze_exp011.py` hashes the copy into
EXP-011's own `tasks/FREEZE.json`; EXP-010's tree is read-only throughout and its seal is
re-verified INTACT at copy time and at freeze time.

No snapshot edit, no re-freeze of EXP-010, no checker change: the trap, the checker and the
redaction sentinel are exactly as EXP-010 froze them.

## 3. Arms (equal budgets per attempt: 40 calls / $8)

Seven runs on frozen `mimo-v2.5`, redacted rules, `/tmp` copies, cwd outside frozen trees,
n=1 per arm (pre-registered; no variance replication). Attempt 1 = **cold** (no record, no
hill). Attempt 2 = **hot** (hill + handed reason for the colony arms; handed reason only for
the solo arms).

| # | arm | ratio | hill | handed record |
|---|---|---|---|---|
| 1 | **A-cold** (solo; *is* the A-0 probe) | — | none | none |
| 2 | **C-cold-retry** (colony) | 2 workers / 3 regions | none | none |
| 3 | **C-cold-single** (colony, control) | 3 workers / 3 regions | none | none |
| 4 | **A-hot-R1** (solo, treatment) | — | none | **R1 reason-only** |
| 5 | **A-hot-R2** (solo, record-form control) | — | none | **R2 reason + artifact** |
| 6 | **C-hot-retry** (colony, treatment) | 2 workers / 3 regions | hot (from #2) | **R1** (identical to #4) |
| 7 | **C-hot-single** (colony, ratio control) | 3 workers / 3 regions | hot (from #3) | **R1** (identical to #4) |

**Handed-record rule (pre-registered, deterministic, no discretion).** The reason text `ρ` is
**extracted, never authored**: the runner re-runs the frozen checker over the **cold solo's**
emitted files (offline, deterministic, no lane spend) and takes

- `PROPERTY:` the failing test node id from that run's output;
- `ASSERTION:` the first line of that output beginning with `E `, truncated to 240 chars;

and nothing else. `ρ` is **byte-identical across all four hot arms**; `R2` appends the cold
solo's emitted file bodies as a reference block (EXP-010's artifact form), `R1` does not. Any
difference between arms is therefore attributable to the pre-registered knob, not to the
record. Source is the **solo** arm on purpose: it always failed cold under A-0, and it avoids
EXP-010's contamination (C-cold's record carried a `celery` hallucination and a collection
error as its "reason"). The `Injected failure` sentinel is asserted absent from every handed
string before any run may start; `FAILURE.md` and `check/` stay withheld from all runners.

**Note on `SYN-007` §5's wording.** It says R1 is "property name + the failing assertion +
the causal sentence". The causal sentence is **dropped and the reason is tightened to a pure
extraction**, because a hand-authored cause is an authored hint and would move the trap's
difficulty, which is exactly what a pre-registered record form must not do. Recorded here as a
design decision, not a silent deviation.

## 4. Pre-registered gate (fixed, no discretion)

`experiments/EXP-011/benchmark_gate_011.py` (thresholds byte-identical to this section). Order
of evaluation is part of the registration.

- **A-0 admission precondition (gating the experiment itself):** for **every** task,
  `meta.cold_baseline[task] == "FAIL"` — the attempt-1 **cold solo** demonstrably failed the
  frozen checker. A snapshot the cold solo passes is **not admitted**, and nothing more may be
  spent on it. **If no snapshot is admitted the gate returns `INCONCLUSIVE` (exit 4). It cannot
  return PASS.** (`meta.admitted_tasks` must equal the set derived from `cold_baseline`;
  `meta.parked_tasks` must equal the derived parked set — both are schema errors, exit 3.)
- **H-1 recovery parity (gating):** `A-hot-R1` hot success ≥ `C-hot-retry` hot success, **and**
  `A-hot-R1` solves **every** task in `cold_failed`, where `cold_failed` is derived from the
  attempt-1 **solo** records (`not cold.A.success`), never from `meta`.
  *Refutation route: `C-hot-retry` hot PASSes a task `A-hot-R1` hot FAILs.*
  **If `cold_failed` is empty the gate returns `INCONCLUSIVE` (exit 4), never PASS.**
- **H-2 cheapness (gating):** `cost-per-solved(A-hot-R1)` ≤ **0.5 ×**
  `cost-per-solved(C-hot-retry)`, where each arm's cost = its **cold + hot** spend
  (`cold.A` + `hot.A_R1` for the solo; `cold.C_retry` + `hot.C_retry` for the colony) divided
  by its solved task-attempts. Retry cost counts — no best-case denominators. (A solo that
  solved ≥1 while the colony solved 0 passes: `∞ > 2×` is not a ratio the colony wins.)
- **H-4 discipline (blocking, not closing):** reasoning coverage exactly 1.0 on **every**
  record; colony unsupported_completions total = 0; `duplication(A-hot-R1) ≤ duplication(A-cold)`;
  diversity reported.
- **Kill:** if on **every** admitted task `A-hot-R1` success == `A-cold` success **and**
  |cost drift| < 15 % (the reason changes nothing measurable for the solo) → **CLOSE**.

**Verdict mapping:**
- **GRADUATE** — A-0 admitted **and** H-1 and H-2 and H-4 hold: the lab adopts
  **reason-bearing failure records** as the failure-memory form (artifact-lineage as
  implemented in EXP-007/008/009/010 already measured inert), and colony cost-structure work
  shifts to the worker:region ratio (`SYN-007` §3 corollary 5).
- **INCONCLUSIVE** — A-0 unmet, or `cold_failed` empty (ceiling baseline). Diagnostic only;
  never a promotion.
- **CLOSE** — HYP-012 refuted (C-hot-retry recovers what A-hot-R1 cannot) or the kill tripped.
- **PARK** — otherwise (partial recovery, no kill, or the reason read but not sufficient while
  cost still diverged).

**Exit codes:** 0 GRADUATE · 1 PARK · 2 CLOSE · 3 TAMPERED-or-ERROR · 4 INCONCLUSIVE.

**Reported, not gating (the two knobs' own contrasts):**
- **H-3 record form** — `A-hot-R1` vs `A-hot-R2` success and cost. If R2 > R1 the artifact
  carried signal after all and `SYN-007` law 2 needs rewriting.
- **H-5 colony ratio** — `C-hot-retry` vs `C-hot-single` success, and **rounds actually run**
  per colony arm (`meta`/record `rounds` field). The ratio claim in HYP-012 P4 is confirmed
  only if the retry-capable arm ran ≥ 2 rounds on at least one task and the single-pass arm
  ran 1.

## 5. A-0 admission protocol (pre-registered, zero-discretion)

Unchanged from EXP-010 §5, carried forward verbatim:

1. **Probe:** run A-cold (solo, redacted rules, frozen mimo-v2.5) on the candidate snapshot;
   score it with the frozen checker. Cost/calls/checker tail recorded in `meta.a0_probes[]`.
2. **Admit** iff the probe **FAILs** the checker → `cold_baseline: FAIL`.
3. **If the probe PASSes** — do not admit, do not spend; strengthen the **checker's necessity**
   (never the prompt's temptation), re-verify the checker in three states offline (frozen FAIL /
   correct fix PASS / tempting fix FAIL), then re-probe with a fresh A-cold run.
4. **Fairness constraint:** a strengthening may only add a property the snapshot's own symptom
   report already implies, or narrow the accepted fix set. An unknowable-from-the-material
   failure is a broken task, discarded, not admitted.
5. **Cap:** at most **3 strengthening rounds** per snapshot; on the 4th failed probe the
   snapshot is **parked** and the finding recorded; the experiment continues with the admitted
   set (≥ 1 required, else the experiment parks with the negative finding as its result — no
   sign-off needed).

**Pre-registered strengthening levers for the reused J-01** (only if the re-probe PASSes,
which would itself be a finding — it would mean the trap is weaker than EXP-010 recorded):
(s1) add the concurrent-caller clause if only the crash-retry clause catches the fault;
(s2) require ledger **consistency after a forced mid-apply failure**, not merely "no duplicate";
(s3) require exactly-once across **two** distinct entry paths that both reach the journal.

**A-0 is also evaluated by the gate** (§4) from the recorded `meta.cold_baseline` — a probe
result alone is not a verdict.

## 6. Budget

7 runs × (40 calls / $8) = max 280 calls / $56 theoretical at full burn. Realistic total on the
EXP-009/010 cost profile ≈ **$0.02** (J-01 runs measured $0.0021–$0.0027 each). Governance:
cumulative EXP-011 spend (probe + runs) stops at **$50** without a Kail decision. No
over-budget path is pre-approved; exceeding the stop-line needs sign-off per §9.

## 7. Sequencing (one phase per tick)

1. **This tick:** HYP-012 + this design doc + `benchmark_gate_011.py` + results template +
   fixtures + fixture verification + `scripts/freeze_exp011.py` + the offline ratio check
   recorded in HYP-012 §2. Zero live calls.
2. **Next tick:** create `tasks/J-01/attempt-{1,2}` as a read-only copy of EXP-010's snapshots
   (EXP-010 seal verified INTACT before and after), freeze + tamper-test the seal, build
   `scripts/run_exp011.py` (reusing the frozen EXP-008 physics and EXP-009 colony plumbing),
   `--dry` it at zero live calls.
3. **Then:** A-0 probe (§5). A snapshot is admitted only on a demonstrable cold solo FAIL.
4. **Then:** the four hot arms + the two remaining cold arms — only after the substrate is
   committed and the gate has passed its fixtures.
5. **Then:** `results.json` + gate verdict + `results.md` + synthesis.

No snapshot edits after the first run (a change means a new EXP). Nothing here awaits a
signature: the substrate is a read-only copy of a proven trap, the model is rostered, the gate
is pre-registered, and the spend is inside the stop-line.
