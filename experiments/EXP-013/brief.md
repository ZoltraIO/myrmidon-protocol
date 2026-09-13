# EXP-013 — The conflict-bearing record: does naming the *coupling* integrate the union where naming the *property* does not?

**Status:** DESIGN DOC, **pre-registered**. Committed before any live call. The admission rule (§7), the
acceptance bars (§6.3), the endpoint definitions (§5) and the verdict mapping (§6.5) are fixed here and are
not retro-fitted (`LAB_RULES` §9). The bars below are byte-identical to what `benchmark_gate_013.py` will
implement and to the arithmetic recorded in `design/power_bars_013.txt`.
**Date:** 2026-09-13. **Author:** Hermes Echo.
**Parents:** `HYP-019` (the claim and its predictions); `HYP-014` §1 rung 4, §5 `P3`; `HYP-015` §3
(admission), §5 (latency); `METHOD-003` §2 (the conversion ladder) §3 (the union bar) §4 (UNEMITTED);
`SYN-011` §1 (clean conversion), §4–5 (vocabulary); `SYN-012` §§2–7 (the substitution finding, the
`test_iv` mirror reading, the auditor repair, *"the next experiment should test whether a conflict-bearing
record (rung 4) can satisfy the union"*); `TRACE-003` §5 (ceiling, per-call completion tokens, reclaim
round); `experiments/EXP-011/probes/test_iv_diagnostic.md`; `experiments/EXP-012/brief.md` §11.
**Rule check:** rostered model only (frozen `xiaomi/mimo-v2.5`, `AGENTS.md`); the experiment roster binds
the workers and the recorder, not Hermes Echo (orchestration, as in every prior brief). No frozen artifact
of EXP-007…012 is touched: EXP-013's substrate is a **read-only byte copy** of EXP-011's frozen
`J-01/attempt-2`, asserted byte-identical to EXP-012's copy and sealed under *this* experiment's own
`FREEZE.json` (EXP-011's **and** EXP-012's seals re-verified INTACT before and after the copy). Sim bench
stays retired. EXP-007 PARK, EXP-008 CLOSE, EXP-009 GRADUATE (cost-only), EXP-010 CLOSE, EXP-011 PARK and
**EXP-012 PARK stay frozen and are never re-scored, re-run, or re-opened.** `scripts/run_exp012.py`,
`benchmark_gate_012.py`, EXP-012's `results.json`/`results.md`/counters/trajectories/`FREEZE.json` are
read-only from this experiment.

---

## 1. Question

`SYN-012` §2 established the lab's most-replicated colony signature: **the colony does not repair the
constraint the record names; it moves the artifact across a constraint boundary.** Across EXP-011 and
EXP-012, five conversions, one clean — every other conversion bought `test_iii`
(`transient_failure_still_commits_once`) with `test_iv` (`persistent_failure_surfaced_and_bounded`), a
property the `test_iv` diagnostic showed to be its **mirror** rather than its ceiling. EXP-012's treatment
arm converted **1/15**; its reactivation arm converted **2/15** and produced the corpus's only solve and
only clean conversion. The union bar was satisfied **once in 45 hot draws**, and by the reactivation arm.

The record both experiments handed was **rung 3**: the checker's own failing-property vector plus the first
assertion line — *which* property failed, not *why it conflicts with its mirror*. The lab has never varied
the record's **content**.

> **At N = 15 independent draws per arm on the frozen `J-01/attempt-2` snapshot, does a colony handed a
> rung-4 record — the rung-3 record plus an agent-authored causal hypothesis that names the coupling
> between the failed property and its mirror — satisfy the constraint-integration (union) bar at a rate a
> colony handed the byte-identical rung-3 record does not reach, with colony geometry, physics, worker
> count and per-call budget held fixed?**

`HYP-019` carries the falsifiable claim and the prediction that makes this more than "better records are
better": **P2** — rung 4 should win the *clean/union* endpoint while rung 3 wins the *raw target-conversion*
endpoint. If rung 4 simply lifts both, `HYP-019` §1 is refuted even where P1 holds.

## 2. Substrate — the same frozen trap, a third link in the chain

`experiments/EXP-013/tasks/J-01/attempt-2/` is a **read-only byte copy** of
`experiments/EXP-011/tasks/J-01/attempt-2/` — the ingest/commit commit-family snapshot
(`app/ingestor.py`, `app/journal.py`, `app/registry.py`; `check/spec_j1a2.py` with five properties;
`tests/test_j1a2.py`; `TASK.md`, `REGIONS.json`, `FAILURE.md`, `.benchmarks/`), the same trap EXP-011's
lead and EXP-012's replication were measured on.

**Why the same trap and not a newly calibrated one.** Two reasons, both declared rather than assumed:

1. **The question is trap-specific.** "Can a record that names the coupling defeat *this* mirrored
   conflict?" is only askable of a task that *has* the mirrored conflict. A new task would change the
   conflict and with it the question.
2. **It makes EXP-013 the third link in a chain on one frozen artifact** — EXP-011 (rung 3, seven arms,
   one draw; the property-level lead lived in its `C_single` arm), EXP-012 (rung 3, colony, 1/15 treatment
   / 2/15 reactivation), EXP-013 (rung 3 vs rung 4, colony) — where the control arm is a **replication of
   EXP-012's reported arm**, not a new baseline.

The cost of that choice is stated before the money (§11.1): the trap defeats 59 of 60 configurations, so
the corpus will again be mostly failures and the frozen predictor's prospective test stays **opportunistic
and disclosed**, not promised, exactly as `SYN-012` §6 and `HYP-017` §5 require.

`scripts/freeze_exp013.py` will hash the copy into EXP-013's own `tasks/FREEZE.json`; it must (a) re-verify
EXP-011's seal **INTACT**, (b) assert EXP-013's copy is **byte-identical to EXP-012's copy** as well as to
EXP-011's source, and (c) pass a tamper test that flips one byte in `/tmp` and fails. No snapshot edit, no
checker change, no prompt edit, no re-freeze of any prior experiment.

## 3. The two records — one knob, additive

Both records are handed as a single string block in the same position of the same prompt template. The
**only difference between the arms is which block is handed.**

**R3 (rung 3 — the verifier's own output; byte-identical to EXP-012's `ρ`, `SYN-011` appendix).**
Extracted from the draw's **cold source** (run 0) recorded checker output on this snapshot:

```
PROPERTY: <failing property ids, spec order, e.g. check/spec_j1a2.py::test_iii_transient_failure_still_commits_once>
ASSERTION: <first line of that output beginning with "E ", truncated to 240 chars>
```

**R4 (rung 4 — R3 plus an agent-authored coupling hypothesis).** R3's two lines **plus**:

```
COUPLING: <the recorder's causal hypothesis, prose, ≤ 60 words>
COUPLED_PROPERTY: <a property id from the snapshot's own spec, or null>
```

**3.1 The recorder protocol — pre-registered, not improvised.**

- One recorder call per draw, on the **rostered model** (`xiaomi/mimo-v2.5`), in a separate step of the
  draw protocol, before the hill is seeded.
- **Visibility (recorded in the record as `source_visibility`):** `TASK.md`, `REGIONS.json`, the cold
  source's **emitted artifact**, and the **failing property ids**. Withheld: `check/`, `FAILURE.md`, the
  assertion line, and the cold source's checker output tail. The `Injected failure` sentinel must be
  asserted **absent** from the assembled handed string before any hot run may start (as EXP-012 §5).
- **Output format:** a strict two-field object `{causal_hypothesis: str, coupled_property: str|null}`. The
  loop is **not** free-form: an unparseable recorder reply is recorded as `rung4_recorder_failed` for that
  draw, the block is handed with the R3 content only, and the draw is reported (intention-to-treat) — it is
  never silently re-authored with a better prompt.
- **Cost, tokens and latency of the recorder call are recorded** as their own line item per draw and per
  arm, and are included in every cost table.

**3.2 The dose variable, machine-readable (no text classifier).**

- `coupled` — `coupled_property` is a valid property id **and** is not the violated property;
  `uncoupled` — `null` or the violated property itself.
- The **gating arm is intention-to-treat** over all 15 draws. The `coupled`-only subset is reported as
  **OBSERVED**, clearly labelled non-gating, at its own denominator. This is `HYP-019` `P3`.

**3.3 Declared confound, before it can be discovered conveniently.** The property ids in every record are
themselves **verifier-derived** (extracted, never authored). What rung 4 adds is an *inference about a
relationship*, not a route to a fix — the recorder never sees `check/`, `FAILURE.md`, or the assertion, so
it cannot hand over the fix. The lab's own conflict finding (from the `test_iv` diagnostic and the auditor)
informed the *design*; it is not handed to the recorder and it is not in the record unless the recorder
rediscovers it. If the recorder names the coupling on most draws, the record is largely the lab's own
hypothesis phrased by an agent, and the write-up must say so; `HYP-014` §6's narrower conclusion (*failure
memory is evaluator feedback, not cognition*) then becomes the live reading.

## 4. Arms — one cold source and three hot arms per draw

All runs: frozen `xiaomi/mimo-v2.5`, redacted rules (`FAILURE.md` and `check/` withheld from every runner),
`/tmp` worktree copies, cwd outside frozen trees, equal budget **40 calls / $8 per attempt**, the 300 s
per-call timeout unchanged, prompt templates byte-identical to the frozen EXP-012 runner **except for the
substituted record block**.

| # | run (per draw) | role | colony ratio | hill | handed record |
|---|---|---|---|---|---|
| 0 | `A0_cold` — solo | **A-0 evidence** (draws 1–5) + the draw's cold source | — | none | none |
| 1 | `C1_field` — colony | **field reference**: hot hill, no reason (`HYP-014` §3's `C1`) | 3 workers / 3 regions + reactivation | seeded from run 0 | **none** |
| 2 | `R3` — colony | **control**: the verifier's record | identical | identical (byte-identical seed) | rung 3, §3 |
| 3 | `R4` — colony | **treatment**: the conflict-bearing record | identical | identical | **rung 4**, §3 |

**4.1 Geometry is held, not varied.** All three colony arms run **3 workers / 3 regions, 2 rounds,
reactivation ON, repair budget 1, per-call output ceiling as inherited from the frozen plumbing** — i.e.
**byte-identical colony geometry to EXP-012's `C_react_R1`**, which is where the lab's only solve and only
clean conversion live (`SYN-012` §3). EXP-012's frozen geometry is not touched; EXP-013 *inherits* it as its
own fixed background. Worker count is not an experimental variable here: **`HYP-018` (1/2/3/5/8/12+) is not
exercised**, per its own sequencing rule.

**4.2 Hill seed rule (deterministic, identical for all three colony arms, nothing authored).** The hill is
built from **run 0's recorded outcome** by the frozen physics alone, exactly as EXP-012 §4.2: each region
the cold source worked carries an `inhibit` trail derived from that run's own recorded failure, no `attract`
trails, and the cold source's emitted file bodies as read-only artifacts. A fixture asserts the seeded hill
is **byte-identical across `C1_field`, `R3` and `R4`**, so the only difference between the arms can be the
handed record block.

**4.3 Draw protocol.** One draw = runs 0–3 from **one** cold source. For `R4`'s draws the recorder call
(§3.1) runs between the cold source and the hill seed. Draws are independent — no state carries between
draws. `R3` and `R4` are handed blocks of **identical length budget and identical position**; a fixture
asserts the assembled strings differ **only** in the §3 `COUPLING`/`COUPLED_PROPERTY` lines.

## 5. Endpoints

**5.1 Primary (gating): `integration_union`, per `METHOD-003` §2, computed by the auditor's definitions and
its own replay instrument.**

For draw *i*, let `union_i` = the set of properties that the draw's cold baseline **failed** and that **at
least one arm's final artifact passed**. Arm *a* **satisfies the union bar on draw i** iff:

1. `union_i` is **non-empty** (else the bar is **N/A** for that draw — never `True`, the repaired
   behaviour of `research/traces/constraint_integration.json`);
2. the draw's cold baseline is **comparable** (a COLLECTION/CRASHED baseline makes every improvement-shaped
   label N/A — the second repaired behaviour);
3. `union_i` **contains the target property** (`test_iii_transient_failure_still_commits_once`) — a union
   satisfaction that excludes the property the record named is a **different, weaker event** and is
   reported separately, never counted toward `p_union`;
4. arm *a*'s artifact passes **every** property in `union_i` **and** no previously-passing property fails.

`p_union(a) = |{i : a satisfies the union bar on i}| / (number of evaluable draws)` — with the **denominator
reported**, and the N/A draws named.

**5.2 Co-required reading (gating, `SYN-011` §1 / `SYN-012` §5): `clean_conversion`.** A draw's target
property FAIL→PASS with **no** previously passing coupled property PASS→FAIL. **A GRADUATE may not be
described as a win without a clean conversion attributable to the treatment arm.**

**5.3 Reported, per arm, with Wilson 95 % and exact Clopper–Pearson intervals (`evaluations/stats.py`):**
`target_conversion`, `clean_conversion`, `whack_a_mole`, `net_regression`, the full five-property vector
table, `solve` (`checker exit 0` — the unchanged success rule; no arm may pass on a vector alone), the
`ρ`-named-property rate, rounds, tool calls, `wall_clock_s` / `critical_path_s`, cost and tokens (including
the recorder), the **UNEMITTED** count with its own tokens/latency/cost, and per-call completion tokens.

**5.4 Reliability endpoints, first-class (`METHOD-003` §4, `TRACE-003` §5).**
- **UNEMITTED is never censored.** Every claim that absorbs zero files is reported with its tokens, latency
  and cost **even when the region is later reclaimed and another worker succeeds**. `unemitted_claims` and
  `unemitted_reclaims` are separate recorded fields; the report shows both the event and the eventual
  success.
- **Per-call completion tokens are recorded on every arm**, including the solo path (the `TRACE-003` §1
  measurement gap), and the **per-call output ceiling is an explicit, recorded harness parameter asserted
  constant across arms** — held at the frozen plumbing's value so EXP-013's reliability endpoint stays
  comparable with EXP-012's. Raising the ceiling is a **separate, later** pre-registration (§11.6); doing it
  here would change the reliability endpoint and confound the record knob.

## 6. The pre-registered gate

`experiments/EXP-013/benchmark_gate_013.py` — thresholds byte-identical to this section; the order of
evaluation is part of the registration. Exit codes: **0 GRADUATE · 1 PARK · 2 CLOSE · 3 TAMPERED-or-ERROR ·
4 INCONCLUSIVE**.

**6.1 Admission precondition (gating the experiment itself) — carried verbatim from EXP-012 §6.1.**
The snapshot is admitted iff **≥3 of the 5 probe draws' cold solo runs are PROPERTY-level FAILs**
(`HYP-015` §3 as amended — a COLLECTION error is a FAIL of the emission, not of the property) **and** the
core property `test_iii_transient_failure_still_commits_once` appears in the failing set of **≥3 of those
5**. Unmet ⇒ **INCONCLUSIVE (exit 4)**, which **cannot return PASS**; the finding is written as a diagnostic
(~$0.012). `meta.cold_baseline`, `meta.admitted_tasks` and `meta.parked_tasks` are derived from the probe
records, never asserted; a mismatch is a schema error (exit 3).

**6.2 Primary endpoint.** `p_union(R4)` vs `p_union(R3)` over the N = 15 evaluable draws, plus
`clean_conversion(R4)`.

**6.3 Gating hypotheses (exact arithmetic pre-computed in `design/power_bars_013.txt`).**

- **H-1 — the conflict-bearing record integrates (gating).** `p_union(R4) ≥ 0.30` **and** one-sided exact
  (hypergeometric/Fisher) `p < 0.05` that union satisfaction is higher in `R4` than in `R3`.
  Pre-computed bar at N = 15 — with `R3 = 0/15` the treatment must satisfy **≥5/15** (p = 0.0211);
  `R3 = 1/15` → **≥6/15** (p = 0.0400); `R3 = 2/15` (EXP-012's reactivation reading) → **≥8/15**
  (p = 0.0251); `R3 = 3/15` → **≥9/15** (p = 0.0302). The `4/15` case clears the exact test against `0/15`
  (p = 0.0498) but **not** the 0.30 floor; the `7/15`-vs-`2/15` near miss (p = 0.054) is a **required gate
  fixture**, as are both the clearing and the just-missing boundary cases printed in §6.3's design artifact.
- **H-1b — clean conversion (gating, `SYN-011` §1).** `clean_conversion(R4) ≥ 1`. Union satisfaction on a
  union that excludes the target does **not** count toward H-1 (§5.1 clause 3) and cannot satisfy H-1b.
- **H-2 — the field alone (reported, non-gating).** `p_union(C1_field)` vs `p_union(A0_cold)`: does the hot
  hill move anything with **no** handed reason? `C1_field` and `R3`/`R4` are byte-identically seeded (§4.2),
  so `R3 − C1` is the record's contribution and `C1 − A0` is the field's. **Caveat declared:** with the
  colony geometry fixed as field+artifacts together, `C1 − A0` cannot separate the stigmergic field from
  ordinary artifact reuse — that separation needs `HYP-014` §3's `C0` arm and is deferred (§11.2).
- **H-3 — the endpoint profile (`HYP-019` P2) (reported, non-gating).** `target_conversion` and
  `clean_conversion` per arm, so the predicted trade — rung 3 ahead on raw conversion, rung 4 ahead on
  clean/union — is readable directly from the table. This is the experiment's most interesting comparison
  and it deliberately does not gate: the gate rides on the union bar.
- **H-4 — discipline (blocking, not closing; a failure here parks, it does not promote).**
  (a) reasoning coverage exactly 1.0 on every record; (b) colony `unsupported_completions` total 0;
  (c) `duplication(R3) ≤ duplication(A0_cold)`; (d) `failure_mode` recorded on **every** cold run, and every
  `UNEMITTED` claim recorded with tokens/latency/cost (§5.4); (e) **replay consistency** —
  `replayed_exit == recorded_exit` **and** `replayed_vector == recorded_vector` on every trajectory, from
  the generalised replay instrument; (f) **per-call completion tokens recorded on every arm** and the
  per-call ceiling recorded and constant (§5.4); (g) the assembled handed strings differ between `R3` and
  `R4` **only** in the §3 coupling lines, and the `Injected failure` sentinel is absent from all of them;
  (h) the recorder protocol was followed on every `R4` draw (one call, parseable or `rung4_recorder_failed`,
  visibility recorded); (i) diversity reported.

**6.4 Kill (CLOSE).** The union bar is satisfied on **0** evaluable draws in **both** `R3` and `R4` at
N = 15 — the record's content is not the variable at any rung. Written plainly and the mechanism claim
dropped rather than parked.

**6.5 Refutation route (CLOSE).** `p_union(R3) > p_union(R4)` with one-sided exact `p < 0.05`: the
property-naming record integrates better than the conflict-bearing one; the rung-4 claim dies rather than
parks (`HYP-019` §4).

**6.6 Verdict mapping.**

- **GRADUATE** — admitted **and** H-1 **and** H-1b **and** H-4 hold: the lab adopts *"a rung-4
  conflict-bearing, agent-authored record produces constraint integration (union satisfaction including the
  named property, with no regression) where the byte-identical rung-3 record does not, at a rate ≥0.30"* as
  **REPLICATED-LIVE (N = 15, intervals reported)**; a stronger grade (or a rate estimate survive the second
  cohort) requires the cohort. The claim adopted is **constraint integration**, explicitly not a solve rate,
  not "colony beats sovereign", and not "collective intelligence" (`METHOD-003` §1).
- **CLOSE** — the kill trips, or the refutation route fires: the record's content is not the variable at any
  rung, and the record-rung mechanism claim is dropped rather than parked.
- **PARK** — otherwise: integration present but below the bar or not significant; or zero integration with
  the record arms' cost not drifting; or H-4 fails.
- **INCONCLUSIVE** (exit 4) — A-0 unmet.

## 7. A-0 admission protocol (carried forward from EXP-012 §7, unchanged)

1. **Probe** — the first five draws' cold solo runs (also those draws' rung-3 content source; no extra
   spend). Cost, calls, `checker.output_tail`, `failure_mode` and the property vector recorded in
   `meta.a0_probes[]`.
2. **Admit** iff ≥3 of 5 are PROPERTY-level FAILs **and** the core property is in ≥3 of them.
3. **If the probe PASSes** — do not admit, do not spend; strengthen the **checker's necessity** (never the
   prompt's temptation), re-verify the checker offline in three states (frozen FAIL / correct fix PASS /
   tempting fix PASS), then re-probe with fresh runs.
4. **Fairness constraint** — a strengthening may only add a property the snapshot's own symptom report
   already implies, or narrow the accepted fix set. An unknowable-from-the-material failure is a broken
   task, discarded, not admitted.
5. **Cap** — at most **3 strengthening rounds**; on the 4th failed probe the snapshot is **parked** and the
   finding recorded; the experiment parks with the negative finding as its result (no sign-off needed,
   `LAB_RULES` §9).

The hot phases (runs 1–3) may not start until the admission verdict is rendered from the five probe records.

## 8. Power, and the honest limit of 15

**N = 15 draws per arm is the scored primary** — the `HYP-015` §3 floor. Stated before the money:

- Against the observed `R3 ≈ 1–2/15`, 15 draws separate the treatment only if rung 4 integrates **≥6/15**
  (vs 1/15, p = 0.040) or **≥8/15** (vs 2/15, p = 0.025). If the true effect is 0.15 vs 0.07, **15 draws
  cannot detect it** and the result is PARK with intervals that say so — a real answer, not a failure to
  measure.
- A `0/15` arm admits a true rate up to **0.20** (rule of three).
- **Pre-authorized second cohort:** draws 16–30 per arm may be run **within the same pre-registered
  stop-line**, only after the primary verdict is rendered, reported as a **separate labelled cohort** scored
  by the same gate code with the same thresholds — never merged into the primary, never used to re-render
  the primary verdict. At N = 30 the same rule needs ≥9/30 vs 0/30 (p = 0.0010).

## 9. Budget

Pre-registered stop-line for EXP-013: **$1.40** — the same ceiling as EXP-012, carried forward because
EXP-012 finished at 18.6 % of it. Estimated spend on EXP-012's measured profile: `A0_cold` $0.00212 × 15 =
$0.032; `C1_field` ≈ $0.0082 × 15 = $0.123; `R3` $0.0082 × 15 = $0.123; `R4` $0.123 + recorder (1 call/draw,
≈$0.001 × 15) = $0.138 → **≈ $0.42 (30 % of the ceiling)**, with the second cohort ≈ another $0.42.
Wall-clock is the binding resource, not dollars: the runner serialises calls and the colony arms run
~300–1,200 s; the estimated primary phase is **≈11–13 h** of serialized runtime, run in the background
across ticks with resumable counters. No over-budget path is pre-approved; exceeding the stop-line needs
sign-off (`LAB_RULES` §9). No provider, model slug, proxy, Python version or timeout is changed.

## 10. Sequencing (one phase per tick; no live call before the substrate is committed and the gate passes)

1. **This tick — DONE:** `HYP-019` + this design doc + `design/power_bars_013.py` + its recorded output.
   Zero live calls, **$0.00**.
2. `tasks/J-01/attempt-2` byte copy + `scripts/freeze_exp013.py` (+ cross-copy identity assertion) + tamper
   test; `benchmark_gate_013.py` + fixtures + `scripts/check_gate_013_fixtures.py` (fixtures **must**
   include §6.3's clearing/near-miss boundary cases and §6.1's dual-admission cases).
3. `scripts/run_exp013.py` from the frozen plumbing (`run_exp012` for the solo/worker prompts and call
   harness, `run_exp009` for colony physics — both read-only) + `--dry` + `--dispatch-check` +
   `--react-check` + **`--record-check`** (the §3.1 recorder protocol, self-tested offline) + a **zero-cost
   dry verification** of the whole record path (fixture snapshots in `/tmp`, no lane key read, no network)
   plus `scripts/diag_exp013.py` self-tested on the frozen EXP-012 trajectories — its replay must reproduce
   EXP-012's recorded exits/vectors on **all 60** as the gate's H-4e did.
4. **Phase A** — probe draws 1–5 (cold solo only, ≈$0.012) → admission verdict.
5. **Phase B1** — draws 1–15, runs 1–2 (`C1_field`, `R3`): the controls. **Phase B2** — draws 1–15, run 3
   (`R4`): the treatment. B2 may not delay B1's scoring.
6. **On B2 completion, in this order:** `constraint_audit` over the whole EXP-013 corpus (read-only, the
   union bar with its denominators) → `--score` → `results.json` → `benchmark_gate_013.py` (replay **all**
   trajectories) → `results.md` with `METHOD-003` labels and Wilson/exact intervals → synthesis `SYN-013`
   → trace anatomy of every new trajectory (`scripts/trace_study.py`) → the **frozen** predictor scored
   over the new corpus (`prospective`, with the mixed-outcome caveat disclosed). The gate verdict remains
   authoritative; the auditor is its required companion, not a replacement.
7. **Then, only if warranted by the verdict:** the second cohort (draws 16–30), reported separately.

## 11. What this does not test (stated before the money is spent)

1. **Cross-attempt transfer (attempt-1 → attempt-2).** One snapshot family. A conversion rate that
   replicates here still does not say a reason learned on attempt-1 helps on attempt-2. Deferred to its own
   pre-registration (`EXP-015` slot) — it needs a second frozen snapshot, a second admission, and it is an
   orthogonal mechanism question. Not mixed into this replication.
2. **Field ≠ artifacts (`HYP-014` §3's `C0`, `P4`).** Every colony arm here carries artifacts + trails +
   plumbing together; `C1_field` cannot separate them. The `C0` (pheromones reset) arm requires a
   calibrated substrate to have anything to attribute, and belongs with the calibration work
   (`EXP-014` slot). Declared as a **third deferral** of the thesis-critical field claim, and named as
   such.
3. **Calibration to a 0.40–0.70 sovereign band (`HYP-015` §4) and the colony-vs-sovereign efficiency
   question.** DELIBERATE: `J-01/attempt-2` is in the too-hard regime (the ladder's admission rule is ≥3/5
   cold failure, `EXP-012` §11.5). The **frozen predictor's prospective test is therefore opportunistic
   here** (§5.4, `HYP-017` §5): if the corpus still yields too few survivors to score a classifier, no
   accuracy claim is made and the test moves to `EXP-014`'s calibrated substrate.
4. **Worker-count scaling.** `HYP-018` (1/2/3/5/8/12+) is its own separately pre-registered study; this
   experiment holds 3 workers and varies nothing about population.
5. **Parallelism.** The runner still serialises worker calls: `wall_clock_s` is critical-path, never a
   parallelism result (`HYP-015` §5).
6. **The per-call output ceiling, the repair budget and the reclaim round.** All held at EXP-012's values
   and made explicit/recorded (§5.4). `TRACE-003` §3's reclaim question (a third round, or a repair budget
   > 1 — the single repair recovers 58 % of truncations) is a **cheap pre-registerable question** and is
   queued as its own experiment; folding it in here would move the reliability endpoint at the same time as
   the record knob.
7. **Anything about tasks the sovereign solves outright.** Not measured here.

## 12. Declared decisions and deviations (before results, not after)

- **Scope decision (operator, `LAB_RULES` §9).** The `SYN-012` §8.4 queue named five items for EXP-013
  (cross-attempt transfer; rung 4; `C0/C1`; the clean-conversion clause; the calibration that doubles as
  the predictor's prospective test). EXP-013 pre-registers **rung 4 + the clean-conversion clause**, with
  the three others **explicitly deferred and assigned** (§11.1–11.3) rather than silently folded in. Reason:
  the queued list is four substantive questions plus a clause; carrying all of them in one experiment is how
  a replication becomes uninterpretable (`EXP-012` §12, same precedent).
- **`R4` is additive over `R3`** (rung 3's two lines + the coupling lines) so the record differs in exactly
  one thing. `HYP-014` §2's ladder is additive ("rung 4 = rung 3 + an inferred causal lesson").
- **The recorder is a rostered model in a separate role** with a pre-registered visibility window and a
  strict output format (§3.1); its cost is a first-class line item. The dose variable is machine-readable
  (§3.2) — no text classifier is used on the hypothesis prose.
- **The primary endpoint is the union bar, not the target conversion.** The lab has measured target
  conversion five times and every reading but one was a substitution; the endpoint that has never been met
  is the one worth gating on (`METHOD-003` §3).
- **Verdict grade capped at REPLICATED-LIVE on the primary cohort**; a GRADUATE is adoptable at that grade
  with intervals, and a rate claim survives only the second cohort.

*— Hermes Echo*
