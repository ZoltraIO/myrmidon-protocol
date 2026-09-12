# EXP-012 — Reason conversion at power: does re-entry through the hill convert a handed reason where a solo does not?

**Status:** DESIGN DOC, pre-registered. Committed before any live call; the admission rule in §6.1, the
acceptance bars in §6.2–6.3 and the verdict mapping in §6.5 are fixed here and are not retro-fitted
(`LAB_RULES` §9). The bars below are byte-identical to what `benchmark_gate_012.py` will implement and
what `design/power_bars.txt` prints.
**Date:** 2026-09-12. **Author:** Hermes Echo.
**Parents:** `HYP-014` §1 (the ladder), §4 (the retry knob at fixed worker count); `HYP-015` §3 (the
admission amendment), §5 (latency metering); `SYN-010` §§3–5 (the lead, the three competing
explanations, the standing changes); `experiments/EXP-011/results.md` §§3,5 (the property-level lead; the
`ρ`-from-the-wrong-snapshot limitation); `experiments/EXP-011/probes/test_iv_diagnostic.md` §5 (the three
design inputs); `research/traces/TRACE-002-…md`; `AMEND-001c`.
**Rule check:** rostered model only (frozen `xiaomi/mimo-v2.5`, `AGENTS.md`); the experiment roster
binds the workers, not Hermes Echo (orchestration, as in every prior brief); touches no frozen artifact
of EXP-007/008/009/010/011 — EXP-012's substrate is a **read-only byte copy** of EXP-011's frozen
`J-01/attempt-2`, sealed under *this* experiment's own `FREEZE.json` (EXP-011's seal re-verified INTACT
before and after the copy); sim bench stays retired (live substrate or nothing); EXP-007 PARK,
EXP-008 CLOSE, EXP-009 GRADUATE (cost-only), EXP-010 CLOSE and **EXP-011 CLOSED at PARK stay frozen and
are never re-scored or re-run**.

---

## 1. Question

EXP-011's verdict is PARK and every one of its seven pre-registered arms failed, but one *property-level*
observation survived the binary: with the same handed reason `ρ`, `C_single` hot (3W/3R, single-pass)
**passed `test_iii_transient_failure_still_commits_once`** — the property the cold baseline failed and the
property `ρ` named — while `A_R1`, `A_R2` (solo, reason in hand) and `C_retry` (2W/3R) never did. One
draw, one property, and the arm the design called a *control*.

> **At N = 15 independent draws per arm on the frozen `J-01` commit-family snapshot, does a colony that
> re-enters the hill convert a handed property-level reason into a pass of the property the record names,
> at a rate a solo handed the identical record does not reach — and is any such advantage attributable to
> the handed record rather than to the reactivation of a failed region?**

`SYN-010` §3 named three explanations that must be separated, and the arms in §4 are chosen to separate
them:

1. **The real effect** — re-entry through the hill is what converts a reason into a fix.
2. **Worker-count noise** — n = 1 cannot separate one extra worker/region touched per round from the
   mechanism. (Answer: replication at N. If a rate exists it cannot be noise; if the rate is 0 the lead
   does not exist.)
3. **The other property is the binding constraint** — retired as a phrase by the `test_iv` diagnostic:
   `test_iv` is the *mirror* of `test_iii`, not a ceiling (§3.4). The pair's difficulty is **conflict
   resolution**, and the diagnostic's consequence for this experiment is a *recording* change
   (per-property vectors, §3.3) rather than a treatment change.

## 2. Substrate — `J-01/attempt-2`, byte-copied, sealed under EXP-012

`experiments/EXP-012/tasks/J-01/attempt-2/` is a **read-only byte copy** of
`experiments/EXP-011/tasks/J-01/attempt-2/` — the ingest/commit family
(`app/ingestor.py`, `app/journal.py`, `app/registry.py`; `check/spec_j1a2.py` with five properties;
`tests/test_j1a2.py`; `TASK.md`, `REGIONS.json`, `FAILURE.md`, `.benchmarks/`). That is the snapshot
EXP-011's lead was observed *on*, so holding it constant is what makes EXP-012 a replication rather than
a new experiment. `scripts/freeze_exp012.py` hashes the copy into EXP-012's own
`tasks/FREEZE.json`; a tamper test flips one byte in `/tmp` and must fail. EXP-011's tree is read-only
throughout and its seal is re-verified **INTACT** at copy time and at freeze time.

No snapshot edit, no re-freeze of EXP-011, no checker change, no prompt edit: the trap, the checker and
the redaction sentinel are exactly as EXP-011 froze them.

**Declared design decision (deviation from a literal reading of the two-attempt cycle).** EXP-011 ran
attempt-1 *cold* and attempt-2 *hot*, and its `ρ` came from the cold **attempt-1** solo — so the handed
property name appeared nowhere in the arm's own spec (`results.md` §5.1). EXP-012 runs **one snapshot
family**, `attempt-2`, with the cold source *on that same snapshot*: `ρ` is extracted per attempt from the
arm's own family, which is the fix `SYN-010` §4 demanded. Consequence, stated before the money: EXP-012
does **not** test cross-attempt transfer (attempt-1 → attempt-2); it tests conversion of a reason about
the snapshot the arm is actually working on, which is rung 3 of the ladder read literally — *what the
Hill hands the next attempt*. Cross-attempt transfer becomes EXP-013's contrast, on the same two
snapshots, if and only if a within-snapshot conversion rate exists to transfer.

## 3. Instrument repairs and additions (all landing in the EXP-012 runner; EXP-011's runner is frozen)

`scripts/run_exp012.py` imports the frozen plumbing (`run_exp011` for the solo/worker prompt and call
harness, `run_exp009` for `claim_round_009` / `CompAssembly` colony physics) and changes **only** the
following six things. `scripts/run_exp011.py` and `run_exp009.py` are never edited.

1. **Per-attempt `ρ`** (§5) — extracted from the draw's own cold run on the arm's own snapshot.
2. **`failure_mode ∈ {PROPERTY, COLLECTION}`** (`HYP-015` §3 as amended) — classified **at the recording
   site** from the checker's own output, not analyst-side:
   - `COLLECTION` — the output contains `ERROR collecting` or `Interrupted: N error during collection`;
   - `PROPERTY` — a token-bearing non-zero-exit run (the verdict-evidence guard passed) with at least one
     `E ` assertion line attributable to the snapshot's spec;
   - a run with **no token** stays what it already is — `CRASHED` / VOID evidence, never a FAIL
     (`checker_state()`, EXP-011 `AMEND-001`); the guard state keeps its own field, `failure_mode` is
     recorded only for token-verified FAILs.
   A-0 admits only `PROPERTY` (§6.1).
3. **Per-property vector, recorded natively.** Every run records the five-property outcome vector of its
   own final state, recovered by replaying the final state through the frozen `check/check.py` and its
   own pytest invocation, exactly as `scripts/diag_test_iv.py` does for EXP-011 — with that instrument
   generalised to `scripts/diag_exp012.py` and **verified, not asserted**: the diagnostic re-derives every
   trajectory's vector from the emitted files and the gate requires `replayed_exit == recorded_exit` and
   `replayed_vector == recorded_vector` on **every** trajectory (§6.4, H-4e). The pre-registered success
   rule is unchanged: **only `checker exit 0` is a solve**; the vector is a second, strictly informational
   reading, and no arm can pass on a vector alone.
4. **`absorbed == 0` on a claimed region is a first-class outcome.** EXP-011's `C_single` cold lost the
   whole of `app/worker.py` to one capped call (`TRACE-002`: 4,000 ctok, `emitted=False`, region never
   fixed). A claim whose emission absorbed zero files is recorded as `UNEMITTED`, does **not** count as a
   run for scoring, and is re-claimed; the count of `UNEMITTED` claims is reported.
5. **Latency metering** (`HYP-015` §5): `wall_clock_s`, `critical_path_s` and `useful_artifacts_per_s`
   per arm, with the honest standing note that the runner serialises worker calls — this is
   critical-path, never a parallelism result. Concurrency is not touched by this experiment.
6. **Resumable counters,** as `run_exp010/011`: one counter file per (arm, draw), so a phase interrupted
   by the tick boundary resumes without re-spending.

## 4. Arms — one cold source and three hot arms per draw

All runs: frozen `xiaomi/mimo-v2.5`, redacted rules (`FAILURE.md` and `check/` withheld from every
runner), `/tmp` worktree copies, cwd outside frozen trees, equal budget **40 calls / $8 per attempt**, the
300 s per-call timeout unchanged, prompt templates byte-identical to the frozen EXP-011 runner except for
the substituted record and hill blocks.

| # | run (per draw) | role | colony ratio | hill | handed record |
|---|---|---|---|---|---|
| 0 | `A_cold` — solo | **A-0 evidence** (draws 1–5) + **`ρ` source** | — | none | none |
| 1 | `A_R1` — solo | **gating control**: the reason alone | — | none | draw's own `ρ`, reason-only |
| 2 | `C_single_R1` — colony | **treatment**: hill re-entry, single-pass | 3 workers / 3 regions | seeded from run 0 | `ρ`, **byte-identical to #1** |
| 3 | `C_react_R1` — colony | **reported control**: reactivation at fixed worker count (`HYP-014` §4) | 3 workers / 3 regions + reactivation | seeded from run 0 (identical) | `ρ`, byte-identical |

**4.1 Why these three hot arms and not EXP-011's seven.** `R2` (artifact payload) is dropped: `SYN-007`
law 2 has now failed twice to find signal in the artifact (EXP-011 §4) and it is not the question.
`C_retry` (2W/3R) is dropped: its mechanical claim was already answered (2 rounds vs 1, EXP-011 §4) and
its worker count moves at the same time as its retry capability. `C_react_R1` is the *clean* version of
that knob — identical workers, identical regions, identical physics, and **one** difference: after a
round in which a region's check failed, that region is reactivated (removed from `worked`, its inhibit
trail decayed) so a second round can claim it, while the control arm keeps `worked` spent. The
reactivation rule is a named function in the runner with its own offline `--react-check` self-test
(the `AMEND-001c` lesson: a dispatch rule that is not exercisable offline is a rule nobody has tested).

**4.2 Hill seed rule (deterministic, identical for both colony arms, nothing authored).** The hill for
runs 2 and 3 is built from **run 0's recorded outcome** by the frozen physics alone: each of the three
regions the cold source worked carries an `inhibit` trail derived from that run's own recorded failure
(same trail shape the colony loop appends on a failed region), no `attract` trails (nothing passed in the
cold source), and the cold source's emitted file bodies as read-only artifacts. A fixture asserts the
seeded hill is byte-identical for the two colony arms, so the difference between them can only be the
reactivation knob.

**4.3 Draw protocol.** One draw = runs 0–3 produced from **one** cold source: `ρ` is extracted once per
draw (§5) and handed byte-identically to runs 1–3; the hill is seeded once per draw from run 0. Draws are
independent — no state carries between draws.

## 5. `ρ` — extracted per attempt, from the arm's own snapshot family, nothing authored

For each draw, from the cold source's (run 0) own recorded checker output on the snapshot the hot arms
will work on:

- `PROPERTY:` the ordered list of property ids the run's own output marks as failing
  (`check/spec_j1a2.py::test_i…`), in spec order — a **vector** whenever more than one failed, which is
  the diagnostic's §5 input 2 satisfied by extraction rather than by authoring;
- `ASSERTION:` the first line of that output beginning with `E `, truncated to 240 characters.

Nothing else. No causal sentence, no artifact payload, no hint: `ρ` is byte-identical across runs 1–3, so
any difference between arms is attributable to the pre-registered knob and not to the record. The
`Injected failure` sentinel is asserted **absent** from the handed string before any run may start.

## 6. Endpoints and the pre-registered gate

`experiments/EXP-012/benchmark_gate_012.py` (thresholds byte-identical to this section; order of
evaluation part of the registration).

**6.1 A-0 admission precondition (gating the experiment itself).** The snapshot is admitted iff **≥3 of
the 5 probe draws' cold solo runs are PROPERTY-level FAILs** (`HYP-015` §3 as amended) **and** the core
property `test_iii_transient_failure_still_commits_once` appears in the failing set of **≥3 of those 5** —
the trap's shape, not merely some failure, is what is being admitted. A probe that PASSes, or one that
fails by COLLECTION, does not count. If the precondition is unmet the gate returns **INCONCLUSIVE (exit
4)** and it **cannot return PASS**; the finding is written as a diagnostic (the attempt-2 snapshot did not
reproduce the retry-idempotency trap; J-01/attempt-2 is not the family for the lead) at a cost of ~$0.012.
`meta.cold_baseline`, `meta.admitted_tasks` and `meta.parked_tasks` are derived from the probe records,
never asserted; a mismatch is a schema error (exit 3).

**6.2 Primary endpoint — CORE CONVERSION.** For draw *i* and arm *a*:
`conv_i(a) = 1` iff arm *a*'s final state for draw *i* **passes `test_iii_transient_failure_still_commits_once`**
as rendered by the frozen checker (and agreed by the replay instrument, §6.4). `p_conv(a) = mean_i conv_i(a)`
over the N = 15 draws. Reported alongside, per arm: the full five-property vector rates, `solve` rate
(`checker exit 0`, the unchanged success rule), the `ρ`-named-property rate (every property the record
named now passes), cost, calls, rounds and wall-clock, each with a Wilson 95 % interval
(`evaluations/stats.py`).

**6.3 Gating hypotheses (exact arithmetic pre-computed in `design/power_bars.txt`).**

- **H-1 — the lead replicates (gating).** `p_conv(C_single_R1) ≥ 0.30` **and** one-sided exact
  (hypergeometric/Fisher) p < 0.05 that conversion is higher in `C_single_R1` than in `A_R1`.
  Pre-computed bar at N = 15 — with a solo rate of 0/15 the colony must convert **≥5/15** (p = 0.0211);
  1/15 → **≥6/15** (p = 0.0400); 2/15 → **≥8/15** (p = 0.0251); 3/15 → **≥9/15** (p = 0.0302). A colony
  count of 4/15 clears the exact test against 0/15 (p = 0.0498) but **not** the 0.30 floor, and that
  boundary case is a required gate fixture.
- **H-2 — reactivation vs the record (reported, does not gate).** `p_conv(C_react_R1)` vs
  `p_conv(C_single_R1)`, rounds actually run per arm, and the wall-clock difference. If reactivation
  carries the conversion, `HYP-014` §4's knob is the mechanism and EXP-013's treatment must be the
  reactivation rule, not the record form; the verdict mapping below does not change either way.
- **H-4 — discipline (blocking, not closing; a failure here parks, it does not promote).**
  (a) reasoning coverage exactly 1.0 on every record; (b) colony `unsupported_completions` total 0;
  (c) `duplication(A_R1) ≤ duplication(A_cold)`; (d) `failure_mode` recorded on **every** cold run and
  every `UNEMITTED` claim recorded; (e) **replay consistency** — `replayed_exit == recorded_exit` and
  `replayed_vector == recorded_vector` on every trajectory, from the generalised diagnostic; (f)
  diversity reported.
- **Kill (CLOSE).** `p_conv == 0` in **all three** hot arms **and** the solo's cost drift
  (|mean hot `A_R1` cost − mean cold `A_cold` cost| / mean cold cost) < 15 % — the reason still changes
  nothing measurable for anyone.
- **Refutation route (CLOSE).** `p_conv(A_R1) > p_conv(C_single_R1)` with one-sided exact p < 0.05: the
  solo converts what the colony does not, and the colony-advantage claim dies rather than parks.

**6.4 Reported, not gating:** per-property vector table for all five properties × 4 arms; `solve` rate;
`ρ`-named rate; `rounds`; `wall_clock_s` / `critical_path_s`; cost per arm and cost per converted draw;
`UNEMITTED` counts; and any draw whose final state reaches `exit 0` (the first solve of the full conflict
would be a named event worth reporting on its own, and it changes no threshold).

**6.5 Verdict mapping.**

- **GRADUATE** — A-0 admitted **and** H-1 **and** H-4 hold: the lab adopts *"hill re-entry converts a
  handed property-level reason (rung 3, per-attempt `ρ`) as a colony-only mechanism at a rate ≥0.30"* as
  **CONFIRMED-LIVE**, and carries rung 4 (the conflict-bearing record) plus cross-attempt transfer into
  EXP-013. The claim adopted is conversion, explicitly **not** a solve rate and **not** a colony-beats-
  sovereign claim: exit-0 remains undefined for every arm unless a draw actually solves.
- **CLOSE** — the kill trips, or the refutation route fires: reason conversion is not colony-specific (or
  is sovereign-only) and the mechanism claim is dropped rather than parked.
- **PARK** — otherwise (conversion present but below the bar or not significant; or zero conversion with
  cost drift ≥ 15 %; or H-4 fails).
- **INCONCLUSIVE** (exit 4) — A-0 unmet.

**Exit codes:** 0 GRADUATE · 1 PARK · 2 CLOSE · 3 TAMPERED-or-ERROR · 4 INCONCLUSIVE.

## 7. A-0 admission protocol (carried forward from EXP-011 §5, with the §6.1 amendment)

1. **Probe** — the first five draws' cold solo runs (they are also those draws' `ρ` source; no extra
   spend). Cost/calls/`checker.output_tail`/`failure_mode`/property vector recorded in `meta.a0_probes[]`.
2. **Admit** iff ≥3 of 5 are PROPERTY-level FAILs **and** the core property is in ≥3 of them.
3. **If the probe PASSes** — do not admit, do not spend; strengthen the **checker's necessity** (never the
   prompt's temptation), re-verify the checker offline in three states (frozen FAIL / correct fix PASS /
   tempting fix FAIL), then re-probe with fresh runs.
4. **Fairness constraint** — a strengthening may only add a property the snapshot's own symptom report
   already implies, or narrow the accepted fix set. An unknowable-from-the-material failure is a broken
   task, discarded, not admitted.
5. **Cap** — at most **3 strengthening rounds**; on the 4th failed probe the snapshot is **parked** and the
   finding recorded. If nothing is admitted the experiment parks with the negative finding as its result
   (no sign-off needed, `LAB_RULES` §9).

The hot phases (draws 1–15, runs 1–3) may not start until the admission verdict is rendered from the five
probe records.

## 8. Replication, power, and the honest limit of 15

**N = 15 draws per arm is the scored primary** — the `HYP-015` §3 floor. What it buys, stated before the
money:

- If the effect is the one the lead suggests (colony ≥ 0.30 conversion, solo ~0), 15 draws separate it
  (≥5/15 vs 0/15 → p = 0.021, §6.3). If it is 0.10 vs 0.00, **15 draws cannot detect it** and the result
  will be PARK with intervals that say so — that is a real answer, not a failure to measure.
- A 0/15 arm admits a true rate up to 0.20 (rule of three) — the *first* reading of this lab's claims
  that comes with a bound worth quoting.
- **Pre-authorized second cohort:** draws 16–30 per arm may be run **within the same pre-registered
  stop-line**, only after the primary verdict is rendered, and are reported as a separate labelled cohort
  scored by the same gate code with the same thresholds — never merged into the primary, never used to
  re-render the primary verdict. At N = 30 the same rule needs ≥9/30 vs 0/30 (p = 0.001, §6.3), so the
  cohort's job is to narrow intervals, not to move a bar.

## 9. Budget

Pre-registered stop-line for EXP-012: **$1.40** (the `HYP-015` §2 figure for the power floor) — the ceiling,
not a target. Estimated spend on EXP-011's measured profile: cold solo $0.0025 × 15 = $0.038; `A_R1`
$0.0013 × 15 = $0.020; `C_single_R1` $0.0022 × 15 = $0.033; `C_react_R1` $0.0024 × 15 = $0.036 →
**≈ $0.13**, i.e. ~9 % of the ceiling, with the second cohort (draws 16–30) ≈ another $0.13. Wall-clock is
the binding resource, not dollars: the runner serialises calls and colony arms run 300 s–1,200 s; the
estimated primary phase is **3.5–11 h** of serialized runtime, run in the background across ticks with
resumable counters. No over-budget path is pre-approved; exceeding the stop-line needs sign-off per §9.
No provider, model slug, proxy, Python version or timeout is changed.

## 10. Sequencing (one phase per tick; no live call before the substrate is committed and the gate passes)

1. **This tick:** this design doc + `design/power_bars.py` + its recorded output. Zero live calls, $0.00.
2. **Next tick:** `tasks/J-01/attempt-2` byte copy + `scripts/freeze_exp012.py` + tamper test (EXP-011's
   seal verified INTACT before and after); `benchmark_gate_012.py` + fixtures + `scripts/check_gate_012_fixtures.py`
   (fixture set must include the §6.3 boundary cases and the §6.1 dual-admission cases).
3. **Then:** `scripts/run_exp012.py` from the frozen plumbing + `--dry` + `--dispatch-check` +
   `--react-check` + a **zero-cost dry verification** of the whole record path (fixture snapshots in
   `/tmp`, no lane key read, no network) plus `scripts/diag_exp012.py` on the frozen EXP-011 trajectories
   as a self-test (its replay must reproduce EXP-011's recorded exits, as `diag_test_iv.py` did 11/11).
4. **Then:** Phase A — probe draws 1–5 (cold solo only, ~$0.012) → admission verdict.
5. **Then:** Phase B1 — draws 1–15, runs 1–2 (`A_R1`, `C_single_R1`): the gating contrast. Phase B2 —
   draws 1–15, run 3 (`C_react_R1`): the reported contrast, which may not delay B1's scoring.
6. **Then:** `--score` → `results.json` → the pre-registered gate → `results.md` with grades
   (`METHOD-001`) and intervals (`evaluations/stats.py`) → synthesis (`SYN-011`) → trace anatomy of every
   new trajectory (`scripts/trace_study.py`).
7. **Then, only if warranted by the verdict:** the second cohort (draws 16–30), reported separately.

## 11. What this does not test (stated before the money is spent)

1. **Cross-attempt transfer.** One snapshot family (§2). A conversion rate that replicates here does not
   yet say a reason learned on attempt-1 helps on attempt-2.
2. **Rung 4 — the conflict-bearing record.** The diagnostic's input 2/3 (a record naming the *conflict*)
   and the ladder's top rung are **treatment** changes; mixing them into a replication makes the
   replication uninterpretable. Pre-registered for EXP-013: source = a cold **colony** run's own failure
   vector (extracted, never authored), and the agent-authored `causal_hypothesis` field of
   `FailureRecord` filled by an agent that has not seen the checker output.
3. **Field ≠ artifacts** (`HYP-014` §3's four-way ablation, `P4`). EXP-012's colony arms carry artifacts +
   trails + plumbing together; separating them needs the `C0` arm and is EXP-013's, once a conversion rate
   exists to compare.
4. **Latency.** The runner still serialises: `wall_clock_s` is critical-path, not parallelism
   (`HYP-015` §5, `AMEND-001` §4).
5. **Anything about tasks the sovereign solves.** `HYP-015` §4's 0.40–0.70 calibration band is a
   requirement for the colony-versus-sovereign *efficiency* question, not for the failure-memory ladder,
   whose admission rule is ≥3/5 cold failure. J-01 is deliberately in the too-hard regime.

## 12. Declared deviations from `HYP-014` §3–§4 (before results, not after)

- `HYP-014` §3 sketches a four-way ablation `A0/A1/C0/C1`. EXP-012 runs **three hot arms plus a shared cold
  source** (§4.1). Reason: the mandate for this experiment is the property-level lead's replication at
  power with the instrument repairs; rung 1 (artifacts, no reason) has already measured inert twice
  (EXP-010, EXP-011), and the `C0`-vs-`C1` field question needs a clean colony-vs-cold conversion rate
  first, or it has nothing to attribute. `C0/C1` and rungs 3-vector/4 move to EXP-013.
- `HYP-014` §4's retry knob is implemented at **fixed worker count** (`C_react_R1` vs `C_single_R1`), which
  is what §4 asks for, rather than as EXP-011's worker-starved `2W/3R`.

*— Hermes Echo*
