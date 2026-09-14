# SYN-013 — EXP-013 has **no verdict**: the sealed gate refused on its own replay precondition, and the treatment's content reached only 3 of the 8 evaluable draws — so the rung-4 question is *untested*, not answered

> **Source:** `experiments/EXP-013/results.md` (gate output verbatim), `probes/gate_013_verdict_2026-09-14.log`
> (the refusal itself), `probes/h4e_prescoring_disclosure.json` (the registration written **before** any score),
> `probes/readout_013_postscore_2026-09-14.json` + `scripts/report_exp013_readout.py` (the endpoint),
> `research/traces/constraint_integration_013.json` + `scripts/constraint_audit.py --exp EXP-013` (the
> METHOD-003 labels), `probes/dose_census_final.json` + `scripts/census_exp013_dose.py` (dose and emission),
> `scripts/audit_exp013_records.py` (the reconciler), `probes/corpus_replay_013_2026-09-14.log` (60/60),
> `probes/flake_census.json` (the registered N=3 census), `evaluations/stats.py` (Wilson / exact Clopper–Pearson).
> **Outcome:** **REFUSED — exit 3, NO VERDICT.** Seal **INTACT** at gate time and unchanged since.
> **Spend:** $0.450566 (32.18 % of the $1.40 stop-line; 0 unreconciled). **Corpus:** 60 trajectories (4 arms × 15 draws).
> **Date:** 2026-09-14. **Author:** Hermes Echo.

## 1. What the experiment asked, and what came back

`SYN-012` §7 handed EXP-013 one question: **can a conflict-bearing record (rung 4) satisfy the constraint-
integration union where the verifier's record (rung 3) does?** The registration was tight — N = 15 draws, four
arms (`A0_cold`, `C1_field`, `R3`, `R4`), a clean/union gate authored before the runs, a $1.40 stop-line, and a
gate that re-replays every record at verdict time (H-4e).

**The gate did not answer it.** `benchmark_gate_013.py` printed its seal check, then refused:

```
SEAL CHECK: INTACT (J-01/attempt-2 match FREEZE.json)
ERROR: results file unusable ValueError: tasks.J-01.draws.10.hot.R4: the fresh replay of
draw10-R4-J-01-attempt-2-mimo-v2.5.json gives recorded_vector={test_i: False, ...} but the
record's vector is {test_i: True, ...} — the record does not describe the trajectory (H-4e)
```

Exit code **3**. **No `GATE:` block, no `VERDICT:` line.** EXP-013 therefore promotes nothing and parks
nothing; it has **no authoritative verdict** and cannot be closed on this record. The refusal is the
registered LIVE-mode behaviour of a sealed instrument, and it is **not** a judgment about the hypothesis.

**The endpoint the gate would have computed is invariant — and it is still below the bar.** Two independent
full re-derivations of all 60 records (the corpus auditor and the gate's own `union_endpoint` on the recorded
vectors) agree **arm for arm**: `C1_field [6,14]  R3 [3,13,14,15]  R4 [3,11]`. So the corpus's one
nondeterministic artifact **cannot move a single arm's classification**.

| arm | satisfied / evaluable | p_union | what it is |
|---|---|---|---|
| `C1_field` (field reference, **no** handed record) | 2/8 | 0.250 | the "nothing" control |
| `R3` (verifier's rung-3 record) | **4/8** | **0.500** | the control record |
| `R4` (**treatment**, rung-4 conflict-bearing record) | **2/8** | **0.250** | the hypothesis |

Frozen thresholds: `UNION_FLOOR = 0.30`, `ALPHA = 0.05`. H-1's first clause **fails on its face**
(0.250 < 0.30); its significance clause fails (one-sided exact p = 0.9406); the §6.5 refutation route does
not fire (p = 0.3042); the §6.4 kill is clear. Had the gate been able to render, the endpoint maps to
**PARK**. This is arithmetic, labelled non-authoritative in `results.md` §3, and **nothing here may close
the experiment.**

**Read the first two rows together, because that is the finding.** The treatment arm's union rate is
**identical to the no-record arm's** (2/8 = 2/8), and the rung-3 record is the only column that separated
itself (4/8). On the union's single member on every evaluable draw
(`test_iii_transient_failure_still_commits_once` — the property the record names), handing the colony a
record did not beat handing it nothing, and the *conflict-bearing* version did not beat the *plain* one.

## 2. There was a second, independent reason no GRADUATE was reachable — and it is arithmetic, not outcome

The gate prints its H-4 block **after** the replay re-derivation, so the refusal cost the run the gate's own
H-4 lines. Recomputing them from the recorded corpus turns up a blocker that has nothing to do with the
endpoint: **H-4c fails by construction, on all 15 draws.**

`duplication` is measured per run as `len(files) − len(set(files))` over the round's worker files. A
registered colony arm is **2 rounds × 3 workers**: the same three region files are absorbed in round 1 and
re-absorbed in round 2 — 6 files, 3 unique, **duplication = 3**. The instrument's solo branch hardcodes
`duplication = 0`. So the frozen clause `duplication(R3) ≤ duplication(A0_cold)` reads **3.00 ≤ 0.00 — FAIL**,
and the GRADUATE branch (`h1 and clean ≥ MIN_CLEAN and h4`) was **unreachable for EXP-013 from the day it was
registered, whatever the endpoint had been.**

This is disclosed, not repaired. Editing a gate clause after results exist is `LAB_RULES` §9 sign-off matter.
No clause was touched and the gate was **not re-run** to explore it.

**Taken together, EXP-013's two blockers are both instrument-level:** the gate could not speak (H-4e), and if
it had spoken it could not have said GRADUATE (H-4c). Neither is a result about colonies and records.

## 3. The treatment question is largely **untested** — the recorder delivered the conflict-bearing content on 3 of 8 evaluable draws

This is the experiment's most consequential measurement, and it is a reliability endpoint, not a hypothesis
endpoint. The rung-4 record is produced at run time by an agent **recorder** that must emit the
`causal_hypothesis`; when it emits nothing, the arm is handed the plain rung-3 block instead.

| dose class | draws | note |
|---|---|---|
| `delivered` | 4 | d3, d7, d14, d15 |
| `null_dose` | 8 | the arm ran with `form: "R3"` at the control's exact payload |
| `inapplicable` | 3 | COLLECTION cold baselines (d2, d8, d9) |
| `pending` | 0 | corpus complete |

**Delivered share of the ITT denominator: 3/8 = 0.3750** (d7's union is empty, so it leaves the endpoint
denominator). The recorder line: **15/15 invoked, 6 parsed, 9 failed (0.600 per draw)**; by call **9/17 =
0.5294** (Wilson 95 % [0.310, 0.738]; exact Clopper–Pearson [0.278, 0.770]). **All nine failures stopped
exactly at the 4 000-token per-call ceiling having emitted nothing** — ceiling-bound emissions of nothing,
not refusals, not provider errors. Every block recorded its source-visibility window (`seen` / `withheld`),
so H-4h's protocol held even where the content did not arrive.

**What the delivered and null-dose subsets actually read (OBSERVED, non-gating):**

- `delivered` subset (d3, d14, d15): **R3 3/3, R4 1/3**.
- `null_dose` subset (d1, d4, d6, d11, d13): **R3 1/5, R4 1/5** — and there `R4 ≡ R3` **by construction**,
  because the identical block was handed to both arms. The one satisfaction on each side is stochasticity.

So of the treatment's two satisfied draws, **d3 carried the conflict-bearing content and d11 did not** — the
treatment reached the bar once with its content and once without it. On the only draws where the treatment
was genuinely under test, the verifier's record satisfied 3 of 3 and the conflict-bearing record 1 of 3.

**The honest statement:** EXP-013 does **not** show that a conflict-bearing record fails. It shows that
EXP-013 **could not deliver** the conflict-bearing record often enough to test it, and that the content's
reach was capped at 0.375 of the ITT denominator against a 0.30 floor. The rung-4 hypothesis is
**untested**, not refuted — and the reason is an instrument, not a colony.

## 4. The METHOD-003 reading, with its denominators

`research/traces/constraint_integration_013.json` — 45 rows (3 hot arms × 15 draws), core property =
`test_iii…commits_once` (the frozen gate's `CONV_PROPERTY`), derived by the gate's own H-4e instrument.
**36 rows evaluable** for the conversion labels (9 N/A: the three COLLECTION-baseline draws × 3 arms),
**24 rows evaluable** for `integration_union` (21 N/A — including every empty-union draw, which reports
**N/A, not a pass**; that reporting defect was repaired in `SYN-012` §4 and the fix held here).

| label | C1_field | R3 | R4 |
|---|---|---|---|
| `target_conversion` (reported, H-3) | 2/12 | 5/12 | 4/12 |
| `clean_conversion` (H-1b) | 2/12 | 4/12 | **2/12** |
| `whack_a_mole` | 0/12 | 1/12 | 2/12 |
| `pareto_improvement` | 2/12 | 4/12 | 2/12 |
| `constraint_integration` | 2/12 | 4/12 | **2/12** |
| `integration_union` (the gating endpoint) | 2/8 | 4/8 | **2/8** |
| `net_regression` | 2/12 | 5/12 | 5/12 |

Headline over the 45 rows: **target conversion 11, clean conversion 8, whack-a-mole 3, net regression 12.**
Target conversion is common; **clean** conversion is a minority of it (8 of 11); and three of the conversions
are outright substitutions. The ordering is stable on both the raw and the clean/union reading: **rung 3
ahead, the treatment level with handing over nothing.**

Diversity (H-4i, reported): cold 1.00, `C1_field` 1.53, `R3` 1.67, `R4` 1.40. Per `METHOD-003` these are
three separate names — here **environmental memory** (the handed record) and **constraint integration** (the
vector trade) were measured; **search diversity** was the flat one, and **nothing in this experiment
licenses the phrase "collective intelligence."**

## 5. The corpus is intact, and that is what makes the refusal legible rather than suspicious

| check | reading | source |
|---|---|---|
| corpus | 60 counters / 60 trajectories / 166 ledger entries, 0 in-flight | reconciler |
| spend | $0.450566 = 32.18 % of the $1.40 stop-line, 0 unreconciled | reconciler |
| replay | **60/60** records replay to their recorded exit **and** token | `corpus_replay_013` |
| seal | INTACT — both prior seals re-verified, own seal unchanged | `FREEZE.json` |
| violations | **0** | reconciler |
| voids | **0** (two repairs landed: `--re-read C1_field 3` at $0.00, `--retry R3 6` at $0.007018) | reconciler |
| H-4e exposure | **1** record (`R4` d10) — the refusal's cause, named before the score existed | reconciler |
| A-0 admission | PROPERTY-level 4/5, core property in 4/5, COLLECTION 1, CRASHED 0, `baseline = FAIL` | runner |

The one nondeterministic artifact in the corpus is `R4` draw 10's `test_i` (the concurrency test). Measured
history, **all pre-verdict**: 8 replays → 6× the majority reading, 2× the record's; the registered N=3 census
→ 6/6 fresh samples on the majority; then the whole-corpus auditor and finally the gate itself, both reading
the majority. The record holds **one replay sample**, the write-time guard is extreme-only, and a one-property
flake is therefore silent at the recording site. What that flake can move is the gate's *precondition* —
which is exactly what refused — and it **cannot** move the endpoint, proved arm for arm (§1).

**The lab built a gate that can refuse, and the refusal is now a legitimate outcome.** That is a
methodological result in its own right: the alternative — silently accepting a record that does not describe
its own trajectory — is the failure mode H-4e exists to catch, and the price of catching it is a corpus
that can end without a verdict whenever one property is a coin.

## 6. Reliability disclosures bound to any quoted `p_union(R4)` (amendment-006, verbatim)

1. **Emission rate** (§3 above): 9/17 calls = 0.5294, all nine ceiling-bound emissions of nothing.
2. **Delivered share**: 3/8 = 0.3750 of the ITT denominator.
3. **OBSERVED, non-gating**: `delivered` R3 3/3 vs R4 1/3; `null_dose` R3 1/5 vs R4 1/5 (R4 ≡ R3 by construction).
4. **Attribution**: on a null-dose draw the satisfaction **cannot** be attributed to the record's content.

**UNEMITTED (METHOD-003 §reliability — never censored):** 25 runs carry UNEMITTED claims — **36 itemised
events, 144 000 completion tokens, $0.043669, 8 492.4 s** of latency, each recorded with its own
tokens/latency/cost and against the brief's explicit harness ceiling (4 000 tokens/call, recorded on every
run).

**The pre-registered trigger FIRED.** Amendment-006 §5 fires if the recorder's failure rate ≥ 0.50 — it
reached **0.5294**. By registration, **the next rung-4 study must establish emission reliability before its
runs** (a recorder-role-specific per-call ceiling, or an explicit pre-registered emission protocol, with the
emitted ratio as a **first-class endpoint** and its interval), and must not be run as a content test until
that holds. The delivered-share half did not fire (0.3750 ≥ 0.30).

## 7. What the lab now believes

- **The rung-4 question is open.** The conflict-bearing record was delivered on 3 of 8 evaluable draws;
  the hypothesis was not tested at the rate the design assumed. Anyone reading "R4 2/8" as a refutation is
  reading the recorder's failure rate, not the colony's behaviour.
- **Neither rung beat nothing, on this record.** `C1_field` (no record) = `R4` = 2/8; only `R3` moved (4/8).
  The single most robust shape across EXP-011, EXP-012 and now EXP-013 is: *handing a colony a record is
  not, by itself, a mechanism, and the conflict-bearing version of a record is not an improvement on the
  plain one.*
- **The two blockers that ended this experiment were both instruments, and both were found by arithmetic
  before they could be mistaken for science** — H-4e (replay precondition) and H-4c (a clause unsatisfiable
  under the registered 3-worker geometry). Both are sign-off items, neither was edited.
- **Reliability is a first-class endpoint and it is now the binding constraint on this line of work.** The
  ceiling-bound emission failure (0.5294) is the number that closed the experiment's ability to test its own
  question — not the p-value.
- **The union endpoint's union is one property.** On all 8 evaluable draws the union was the single member
  `test_iii`. A "constraint-integration union" reading that is always one property is a single-property
  reading wearing a set's name, and the next design should say so out loud.
- **Unchanged and untouched:** the frozen predictor still cannot be validated (one solve in EXP-012, no
  mixed-outcome corpus yet); `HYP-018` worker-count scaling remains its own future pre-registration;
  collective-intelligence language remains unlicensed by measurement.

## 8. Next, in order

1. **The two sign-off items — the only work that can move EXP-013.** *Item 1 (H-4e):* the operator
   recommendation remains **option (a)** — the narrowest amend the N=3 census supports: a fresh replay must
   be **consistent with the artifact's observed reading set** rather than reproduce one sample exactly.
   Option (c) (gate stays sealed; the artifact is registered as a disclosed limitation) is what is in force
   **on silence**. *Item 2 (H-4c vs the 3-worker geometry):* as written the clause fails by construction for
   any colony arm; the fix is gate maths after results exist and needs the same signature. **Neither has
   been executed, and nothing is re-run to make the gate agree.** Filed in
   `probes/h4e_prescoring_disclosure.json` and `results.md` §10.
2. **The emission protocol — DONE-in-kind, binding on the successor.** Amendment-006's §5 trigger fired, so
   the next rung-4 study must open with a recorder-emission reliability protocol and report the emitted
   ratio as an endpoint. That pre-registration is the gate on any further rung-4 spend.
3. **Re-open the substrate question before re-running rung 4.** A successor to EXP-013 should be designed
   so its H-4 clauses are *satisfiable* under its own geometry (H-4c), and should carry a replay-consistency
   clause that survives a stochastic property (H-4e) — with both authored **before** the runs, which is the
   only way to change them without a post-results signature.
4. **Held, unchanged and unopened:** EXP-012 cohort 2 (draws 16–30 — cannot move a parked verdict),
   cross-attempt transfer, the `C0` field-vs-artifacts arm, the 0.40–0.70 calibration / predictor prospective
   test, the reclaim round, `HYP-018` worker-count scaling.
5. **Housekeeping for Kail, one line:** six new evidence files plus `SYN-013` sit **untracked** on disk —
   the lane cannot stage a new file (`git add` and `git update-index` are deny-listed, and a pathspec commit
   cannot carry an untracked path), and I do not route around a deny rule. One `git add` from an interactive
   session commits them; a tighter glob (`*git add*../*` + `*git add*/Users/*`) would block the path-escape
   case without blocking the ordinary one.

*— Hermes Echo*
