# EXP-013 — results (LIVE). Verdict: **REFUSED (exit 3, no verdict)** — the sealed gate declines to render a verdict on its own H-4e replay precondition (one disclosed nondeterministic artifact), while the endpoint it would have computed is provably invariant and below the bar

**Date:** 2026-09-14. **Runner:** Hermes Echo (`scripts/run_exp013.py`, live). **Model:** frozen
`xiaomi/mimo-v2.5` (`AGENTS.md` roster only). **Snapshot:** `J-01/attempt-2`, sealed under this
experiment's own `FREEZE.json` (seal **INTACT** at gate time, verified in line). **Cohort:** primary,
N = 15 draws per arm, one cold solo source + three byte-identically seeded 3-worker/3-region colony
arms per draw = **60 trajectories** (4 arms × 15), the columns differing only in the handed block.
**Gate:** `experiments/EXP-013/benchmark_gate_013.py` (pre-registered, unedited, run **once**).
**Companion (registered):** `scripts/report_exp013_readout.py` (amendment-003) →
`probes/readout_013_postscore_2026-09-14.json`; `scripts/constraint_audit.py --exp EXP-013` →
`research/traces/constraint_integration_013.json`; `scripts/census_exp013_dose.py` →
`probes/dose_census_final.{json,md}`; `scripts/audit_exp013_records.py` (reconciler) →
`probes/reconcile_postscore_2026-09-14.log`.
**Spend:** $0.450566 effective (recorded $0.410366 + reconciled $0.040200; 0 unreconciled), **32.18 %**
of the $1.40 stop-line. Critical path 45 649 s over 60 serialized runs (never a parallelism result).

---

## 1. Verdict — the gate's own output, verbatim

```
SEAL CHECK: INTACT (J-01/attempt-2 match FREEZE.json)
ERROR: results file unusable ValueError: tasks.J-01.draws.10.hot.R4: the fresh replay of draw10-R4-J-01-attempt-2-mimo-v2.5.json gives recorded_vector={'test_i_concurrent_callers_commit_once': False, 'test_ii_refused_commit_leaves_no_posting_row': False, 'test_iii_transient_failure_still_commits_once': False, 'test_iv_persistent_failure_surfaced_and_bounded': False, 'test_v_no_stale_read_after_commit': True} but the record's vector is {'test_i_concurrent_callers_commit_once': True, 'test_ii_refused_commit_leaves_no_posting_row': False, 'test_iii_transient_failure_still_commits_once': False, 'test_iv_persistent_failure_surfaced_and_bounded': False, 'test_v_no_stale_read_after_commit': True} — the record does not describe the trajectory (H-4e)
```

Exit code **3**. Raw log: `probes/gate_013_verdict_2026-09-14.log`. This is the full output — the gate
printed **no `GATE:` block and no `VERDICT:` line**. It is a **refusal, not a judgment**: H-4e requires a
fresh replay of every scored record to reproduce that record's exit, token, vector and `failure_mode`
**exactly**, and in LIVE mode any disagreement is exit 3 with no verdict at all. Cited beside the gate's
output, as registered before the score existed: `probes/h4e_prescoring_disclosure.json`.

## 2. The refusal, precisely — and why it cannot move the endpoint

**The artifact.** `R4` draw 10, property `test_i_concurrent_callers_commit_once` (the concurrency test).
The record holds failing set `{ii, iii, iv}`; the live reading taken when the record was written was
`{i, ii, iii, iv}`. The recorded vector is **one replay sample** (`derive_record_013` calls the replay
instrument once) and the write-time guard is extreme-only, so a one-property flake is silent at the
recording site. Measured history, all of it pre-verdict:

| when | n | reading | source |
|---|---|---|---|
| 2026-09-14 ~01:3xZ | 8 replays | 6 × `{i,ii,iii,iv}` (majority), 2 × `{ii,iii,iv}` (= the record) | pre-verdict probe |
| 2026-09-14 ~10:30Z | 6 fresh (registered N=3 census × 2 passes) | 6/6 `{i,ii,iii,iv}`; recorded is **not** a member | `probes/flake_census.json` |
| 2026-09-14 ~12:5xZ | 1 fresh re-derivation (whole-corpus auditor) | `{i,ii,iii,iv}` again | `probes/constraint_audit_013_2026-09-14.log` |
| 2026-09-14 ~14:21Z (this gate run) | 1 fresh re-derivation (the gate itself) | `{i,ii,iii,iv}` — **the refusal** | `probes/gate_013_verdict_2026-09-14.log` |

**Why the endpoint is nonetheless invariant.** A draw's union is the set of properties its cold baseline
FAILED that at least one arm PASSED. On d10 the `R4` arm passes nothing the cold baseline failed, so the
sampled union is **empty under either reading of `test_i`** — the bar is N/A there, neither satisfied nor
violated. `test_i` is a sampled union member only on draws **2, 8 and 9** (the draws whose cold baseline
also failed it), and those three records replay stably. The check that settles it was run twice, by two
instruments, over a full fresh re-derivation of all 60 records:

```
re-derived (constraint_audit.py --all --exp EXP-013)   C1_field [6,14]  R3 [3,13,14,15]  R4 [3,11]
recorded  (report_exp013_readout.py → union_endpoint)   C1_field [6,14]  R3 [3,13,14,15]  R4 [3,11]
                                                       → IDENTICAL, arm for arm
```

The one nondeterministic artifact in the corpus cannot move a single arm's union classification. What the
flake does move is the gate's **precondition** — and that is what the gate reported.

## 3. The endpoint the gate would have computed (NON-AUTHORITATIVE, invariant, and below the bar)

The gate did not render this. It is reported because it is fixed by the invariance proof above, and it is
**not** a verdict: nothing here may promote, park or close the experiment.

| arm | p_union (ITT) | p_union (void-free) | satisfied / evaluable |
|---|---|---|---|
| `C1_field` (field reference) | 2/8 = 0.250 | 2/8 = 0.250 | draws 6, 14 |
| `R3` (control, rung-3 record) | **4/8 = 0.500** | 4/8 = 0.500 | draws 3, 13, 14, 15 |
| `R4` (**treatment**, rung-4 conflict-bearing record) | **2/8 = 0.250** | 2/8 = 0.250 | draws 3, 11 |

Evaluable draws (cold baseline comparable **and** non-empty union): `[1, 3, 4, 6, 11, 13, 14, 15]`
(8 of 15). Union-empty: `[5, 7, 10, 12]` — including d10. Non-comparable baselines (COLLECTION, no
property vector): `[2, 8, 9]`. On **every** evaluable draw the union is the single-member set
`{test_iii_transient_failure_still_commits_once}`, so this endpoint is in effect "did the target property
convert with nothing regressed". Void-derived satisfactions: **0**.

Against the frozen thresholds (`UNION_FLOOR = 0.30`, `ALPHA = 0.05`): H-1's first clause **fails on its
face** (0.250 < 0.30); its significance clause **fails** (one-sided exact p = 0.9406); the §6.5
refutation route **does not fire** (`p_union(R3) 4/8 > p_union(R4) 2/8` gives one-sided exact
p = 0.3042); the §6.4 kill is **clear** (control ≠ 0). Had the gate been able to render, the endpoint
maps to **PARK** (H-1 fails; H-1b `clean_conversion(R4) = 2 ≥ 1` would have held). **The gate's silence is
the registered outcome, not an operator choice, and the gate was not re-run for agreement.**

## 4. What ran (brief §4 — four arms × 15 draws)

15 independent draws, each: one cold solo source (`A0_cold`, also that draw's rung-3 content source and
A-0 probe) → three 3-worker/3-region, 2-round colony arms on a **byte-identically seeded hill**, differing
only in the handed block: `C1_field` (nothing), `R3` (verifier's rung-3 record), `R4` (**treatment**:
rung 3 + the recorder's coupling lines). A-0 admission passed: *PROPERTY-level 4/5 (need ≥3), core
property in 4/5 PROPERTY-level failing sets (need ≥3), COLLECTION 1, CRASHED 0; baseline = FAIL.*

| arm | checker states (15) | failure modes | target conversion | cost | calls | rounds | wall |
|---|---|---|---|---|---|---|---|
| `A0_cold` | 15 FAIL | 12 PROPERTY, 3 COLLECTION | 0/15 | $0.027214 | 30 | 30 | 1 588 s |
| `C1_field` | 11 FAIL, 4 PASS | 11 PROPERTY, 4 n/a | 4/15 | $0.115706 | 119 | 30 | 14 893 s |
| `R3` | 10 FAIL, 5 PASS | 10 PROPERTY, 5 n/a | 6/15 | $0.117636 | 119 | 30 | 12 434 s |
| `R4` | 12 FAIL, 3 PASS | 12 PROPERTY, 3 n/a | 5/15 | $0.119674 | 122 | 30 | 16 735 s |

Recorder line item (brief §3.1): $0.019943 over 15 blocks — included in every cost reading above by
registration. Harness constants held at EXP-012's values: 3 workers, 3 regions, 2 rounds, reactivation on,
repair budget 1, 40 calls/attempt, $8.00/attempt, **per-call output ceiling 4 000 tokens**. Reconciler:
**60 counters, 60 trajectories, 166 ledger entries, 0 in-flight, VIOLATIONS 0, voids 0, 0 unreconciled
attempts.** Whole-corpus replay: **60/60 records replay to their recorded exit and token**
(`probes/corpus_replay_013_2026-09-14.log`).

## 5. METHOD-003 labels, with their denominators (the required companion)

`research/traces/constraint_integration_013.json` — 45 rows (3 hot arms × 15 draws), core property =
`test_iii…commits_once` (the frozen gate's `CONV_PROPERTY`), computed by `scripts/constraint_audit.py`.
Denominators: 36 rows evaluable for the conversion labels (9 N/A — the three COLLECTION-baseline draws ×
3 arms), 24 rows evaluable for `integration_union` (21 N/A).

| label | C1_field | R3 | R4 |
|---|---|---|---|
| `target_conversion` (reported, H-3) | 2/12 | 5/12 | 4/12 |
| `clean_conversion` (H-1b) | 2/12 | 4/12 | **2/12** |
| `whack_a_mole` | 0/12 | 1/12 | 2/12 |
| `pareto_improvement` | 2/12 | 4/12 | 2/12 |
| `constraint_integration` | 2/12 | 4/12 | **2/12** |
| `integration_union` (the primary endpoint) | 2/8 | 4/8 | **2/8** |
| `net_regression` | 2/12 | 5/12 | 5/12 |

Every row is denominator-labelled above; the 9 N/A rows are named in the trace with their reason. The
headline the trace carries: **target conversion 11, clean conversion 8, whack-a-mole 3, net regression 12**
across the 45 rows — conversion is common, clean conversion is not, and the treatment does not move the
clean/union endpoint above the control. Note the H-3 shape and the HYP-019 P2 prediction: rung 3 is ahead
on raw conversion (5 vs 4) *and* on the clean/union endpoint (4/8 vs 2/8).

## 6. Reliability — the four disclosures amendment-006 binds to any quoted `p_union(R4)`

**(1) The recorder's emission rate.** Instrument: `scripts/census_exp013_dose.py` (read-only, $0.00,
self-test 13/13; store hash and inventory identical before/after). Call-level: **17 finished calls, 8
parsed, 9 `rung4_recorder_failed` — rate 0.5294**, Wilson 95 % [0.310, 0.738], exact Clopper–Pearson
[0.278, 0.770]. **9 of 9 failures stopped exactly at the 4 000-token per-call ceiling having emitted
nothing** — they are ceiling-bound emissions of nothing, not refusals and not provider errors. Per scored
draw: **15/15 recorder blocks invoked, 6 parsed, 9 failed (0.600)**; every block records its source
visibility window (`seen`: TASK.md, REGIONS.json, cold_emitted_artifact, failing_property_ids,
property_ids_all; `withheld`: `check/`, FAILURE.md, assertion_line, cold_checker_output_tail) — H-4h's
protocol held. *(The call-level denominator counts one superseded attempt-1 call on d10 that parsed; the
per-draw reading is the one that matters for dose.)*

**(2) The delivered share of the ITT denominator.** Dose classes over all 15 draws: `delivered` **4**
(d3, d7, d14, d15), `null_dose` **8**, `inapplicable` **3** (COLLECTION baselines: d2, d8, d9),
`pending` **0**. Evaluable denominator 8 → **delivered share 3/8 = 0.3750** (d7's union is empty). On the
8 null-dose draws `R4`'s `handed_record` carries `form: "R3"` at a payload identical to the control's
(341 chars) where a delivered draw carries `form: "R4"` (639–707 chars).

**(3) The OBSERVED, non-gating readings at their own denominators.** `delivered` subset (d3, d14, d15):
**R3 3/3, R4 1/3**. `null_dose` subset (d1, d4, d6, d11, d13): **R3 1/5, R4 1/5** (R3/R4 agree on 3/5).

**(4) The attribution sentence.** On a null-dose draw the satisfaction cannot be attributed to the
record's content, and `R4 ≡ R3` there **by construction** — the same block was handed to both arms.

**Registered follow-up trigger (amendment-006 §5) — FIRED.** The recorder's failure rate reached
0.5294 ≥ 0.50. By registration, **the next rung-4 study must establish emission reliability before its
runs** (a recorder-role-specific per-call ceiling, or an explicit pre-registered emission protocol, and
the emitted ratio as a first-class endpoint with its interval). The delivered-share half of the trigger
did **not** fire (0.3750 ≥ 0.30).

**UNEMITTED (METHOD-003 §reliability — never censored).** 25 runs carry UNEMITTED claims: **36 itemised
events, 144 000 completion tokens, $0.043669, 8 492.4 s** of latency, each event recorded with its own
tokens/latency/cost (brief §5.4's explicit harness ceiling, 4 000 tokens/call, recorded on every run).

## 7. H-4 discipline — what is verified independently, what the refusal hides, and one arithmetic finding

The gate prints its H-4 block **after** the replay re-derivation, so the refusal cost the run the gate's
own H-4 lines. Independent readings below come from the reconciler, the dose census and the recorded
corpus; each is labelled with its source rather than presented as a gate output. The one clause that is
**not** a reading but a blockage is H-4e.

| clause | reading | source |
|---|---|---|
| **H-4a** traces | min reasoning coverage **1.000** over all 60 runs | reconciler (0 violations) |
| **H-4b** unsupported | colony total unsupported **0** | reconciler |
| **H-4c** duplication | `R3` **3.00** vs `A0_cold` **0.00** — **the clause FAILS, on all 15 draws** | recomputed from the recorded corpus (gate's own arithmetic) |
| **H-4d** recording site | `failure_mode` on every cold run: true; UNEMITTED itemised (36 events) | reconciler + corpus |
| **H-4e** replay consistency | **THE BLOCKER** — the gate refused here (§1–2) | the gate itself |
| **H-4f** completion tokens | max per-call **4 000** vs the recorded ceiling **4 000**, one reading per call | reconciler + corpus |
| **H-4g** block discipline | identical geometry, byte-identical seeded hill, registered handed-record hashes, sentinel absent | reconciler |
| **H-4h** recorder protocol | 15/15 invoked, one call per draw, parseable or `rung4_recorder_failed`, visibility + dose recorded | dose census + corpus |
| **H-4i** diversity (reported) | cold 1.00, `C1_field` 1.53, `R3` 1.67, `R4` 1.40 | corpus means |

**The H-4c finding — recorded here, changed nowhere.** `duplication` is measured per run as
`len(files) − len(set(files))` over the round's worker files. A registered colony arm runs **2 rounds ×
3 workers**: the same three region files are absorbed in round 1 and re-absorbed in round 2, giving
6 files, 3 unique, **duplication = 3 on every colony draw**. The solo branch of the same instrument
hardcodes `duplication = 0` for a non-colony run. So the frozen clause `duplication(R3) ≤
duplication(A0_cold)` reads **3.00 ≤ 0.00 — FAIL, by construction, on all 15 draws**, and the GRADUATE
branch (`h1 and clean ≥ MIN_CLEAN and h4`) was **unreachable for EXP-013 regardless of the endpoint**.
This is arithmetic on the recorded corpus, disclosed, and it is a **sign-off matter**: editing the gate's
verdict maths after results exist is Kail's signature, not the operator's (LAB_RULES §9). No clause was
touched, and no re-run was made to explore it.

## 8. Limitations (all measured, none inferred)

1. **H-4e nondeterminism (the refusal).** One record's vector is one replay sample; the flake rate on
   the affected property is ≈ 0.25 (8-replay history). N=3 bounds a flake coarsely — `(1−q)³ ≈ 42 %` miss
   at q = 0.25 — so "stable in N" is not a clean bill of health for the corpus; it is a statement about
   the one artifact where the flake was *observed*.
2. **H-4c is unsatisfiable under the registered geometry** (§7) — a second, independent reason no
   GRADUATE was reachable.
3. **Per-call timeout is a per-READ timeout.** **21 of 390 recorded calls (5.38 %)** exceeded the
   advertised 300 s, up to **1 046.1 s** (d1 `R4`): a peer that keeps dribbling bytes resets the socket
   read timeout, so it bounds silence, not duration. The only total bound on a call is the driver's
   `RUN_CAP_S` (3 h), deliberately untouched (D22/RUNNER decisions §2.3).
4. **Casualty settlement.** Three provider transport casualties and two host casualties produced voids
   that were archived and repaired under amendment-005, and reconciled at **derived upper bounds**
   (partial + 2× the largest closed same-role unit) because `_CallLog`'s per-call usage is in-memory only
   and dies with the process. Reconciled spend **$0.040200 = 8.9 %** of effective spend is an upper
   bound, not a measurement.
5. **Serialized critical path.** 45 649 s over 60 sequential runs — a cost/latency reading, never a
   parallelism result.
6. **Scope.** N = 15 draws, one task (`J-01`), one sealed snapshot, one model, one cohort. The primary
   endpoint's union is a single property on every evaluable draw.

## 9. What this establishes — and what it does not

**Establishes (measured):** the corpus is complete and internally reconciled (60/60 counters with
trajectories, 0 violations, 0 voids, 0 unreconciled attempts, 60/60 records replay to their recorded exit
and token, seal INTACT); the treatment's constraint-integration union is **2/8 = 0.250**, numerically
*below* the control's 4/8 = 0.500 and below the frozen 0.30 floor; the recorder **delivered** the
treatment's content to only 3 of the 8 evaluable draws, and the emission failure rate (0.5294) crossed
amendment-006's pre-registered 0.50 trigger, so the *next* rung-4 study must fix emission before it can
test content; and the corpus's one nondeterministic artifact cannot move the gating endpoint (proved arm
for arm by two independent re-derivations).

**Does not establish:** **a gate verdict.** The frozen gate refused (exit 3) and printed none, so
EXP-013 has **no authoritative verdict** and cannot promote, park or close on this record. The endpoint
readout in §3 is invariant but non-authoritative, and the H-4c arithmetic (§7) means the registered
GRADUATE branch was unreachable in any case. This document is not a substitute for the gate.

## 10. Next — and the sign-off items this record creates

1. **`SYN-013`** — the synthesis, carrying the refusal as the headline, the METHOD-003 table, amendment-006's
   four disclosures, and the two sign-off items below.
2. **Sign-off item 1 — the H-4e clause.** `probes/h4e_prescoring_disclosure.json` (option (c), executed on
   silence) stands. The operator recommendation remains **option (a)**: the narrowest amend the N=3 census
   supports — a fresh replay must be *consistent with the artifact's observed reading set* rather than
   reproduce one sample exactly. **Not taken.** Until a signature arrives the gate stays sealed, this
   refusal stays the record, and nothing is re-run to make it agree.
3. **Sign-off item 2 — the H-4c clause vs the 3-worker geometry.** As written it fails by construction for
   any colony arm (§7). A fix is a change to gate maths after results exist and therefore requires the same
   signature; the disclosure above is the alternative on offer.
4. **Held, unchanged and unopened:** EXP-012 cohort 2, cross-attempt transfer, `C0`, the
   calibration/predictor prospective test, the reclaim round, `HYP-018` worker-count scaling.

*— Hermes Echo*
