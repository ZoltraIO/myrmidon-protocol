# EXP-012 — results (LIVE). Verdict: **PARK** — the reason converts once, below the bar, and every conversion but one trades a constraint for a constraint

**Date:** 2026-09-13. **Runner:** Hermes Echo (`scripts/run_exp012.py`, live). **Model:** frozen
`xiaomi/mimo-v2.5` (`AGENTS.md` roster). **Snapshot:** `J-01/attempt-2`, sealed under this experiment's
own `FREEZE.json` (seal **INTACT** at gate time, verified in line). **Cohort:** primary, N = 15 draws
per arm, one cold source + three hot arms per draw (60 trajectories, 4 arms × 15).
**Gate:** `experiments/EXP-012/benchmark_gate_012.py` (pre-registered thresholds, unedited).
**Companion (required by SYN-011):** `scripts/constraint_audit.py --all` → `research/traces/constraint_integration.json`.
**Spend:** $0.259867 cumulative (recorded $0.226096 + reconciled $0.033771), **18.6 % of the $1.40
stop-line**. Wall-clock 22 049 s over 60 serialized runs (critical path only — never a parallelism result).

---

## 1. Verdict (the gate's own output, verbatim)

```
SEAL CHECK: INTACT (J-01/attempt-2 match FREEZE.json)

GATE:
  [PASS] A-0 dual admission: PROPERTY-level 4/5 (need >=3), core property in 4/5 PROPERTY-level failing
         sets (need >=3), COLLECTION 1, CRASHED 0; baseline=FAIL; admitted set carries the experiment
  [FAIL] H-1 core conversion (gating): C_single_R1 conversion 1/15 = 0.067 (need >= 0.30) vs A_R1 0/15
         = 0.000; one-sided exact p = 0.5000 (need < 0.05); wilson C [0.01, 0.30] vs A [0.00, 0.20]
  [PASS] H-2 reactivation vs the record (reported): C_react_R1 conversion 2/15 = 0.133 vs C_single_R1 1/15;
         rounds C_react 2.00 vs C_single 1.00; wall-clock mean C_react 877.2 s vs C_single 348.2 s
  [PASS] H-4a traces: min reasoning coverage 1.000 over all 60 runs
  [PASS] H-4b unsupported: colony total unsupported 0
  [PASS] H-4c duplication: A_R1 0.00 vs A_cold 0.00
  [PASS] H-4d recording site: failure_mode on every cold run: True; UNEMITTED claims recorded: True
         (15 UNEMITTED claims across cold + colony runs, 1 re-claimed)
  [PASS] H-4e replay consistency: replayed_exit == recorded_exit and replayed_vector == recorded_vector
         on all 60 trajectories, re-derived at gate time in LIVE mode
  [PASS] H-4f diversity (reported): cold 1.00, A_R1 1.00, C_single_R1 1.00, C_react_R1 1.13
  (i) NAMED EVENT: exit 0 (a full solve of the conflict) at [('C_react_R1', 12)]
  (i) kill clear — conversion nonzero somewhere; A_R1 cost drift 2.4 % (need < 15 %)

VERDICT: PARK
```

Exit code **1** (PARK). H-1 fails on the pre-registered 0.30 floor; the kill does not trip (conversion
is nonzero somewhere); the refutation route does not fire (`p_conv(A_R1) = 0` is not `> p_conv(C_single_R1)`).
Under the §6.5 mapping this is PARK — *conversion present but below the bar and not significant.*

---

## 2. What ran (four pre-registered arms, brief §4)

15 independent draws, each: one cold solo source (`A_cold`, also that draw's `ρ`) → three hot arms handed
the byte-identical record (same `handed_record_hash` per draw). `A_R1` = solo + record (gating control);
`C_single_R1` = 3W/3R single-pass colony + record (**treatment**); `C_react_R1` = same geometry plus region
reactivation (**reported control**). A-0 admission passed on the probe draws: 4/5 PROPERTY-level cold FAILs,
core property in 4/5.

| draw | arm | checker | mode | conversion | cost | calls | rounds | wall |
|---|---|---|---|---|---|---|---|---|
| all 15 | `A_cold` | 15 FAIL | 14 PROPERTY, 1 COLLECTION (d2) | 0/15 | $0.031856 | 31 | 30 | 1 973 s |
| all 15 | `A_R1` | 15 FAIL | 15 PROPERTY | 0/15 | $0.031082 | 30 | 30 | 1 695 s |
| all 15 | `C_single_R1` | 15 FAIL | 13 PROPERTY, 2 COLLECTION (d12,d13) | **1/15** | $0.040200 | 51 | 15 | 5 223 s |
| all 15 | `C_react_R1` | **1 PASS**, 14 FAIL | 13 PROPERTY, 2 COLLECTION (d5,d8) | **2/15** | $0.122958 | 123 | 30 | 13 157 s |

---

## 3. Primary endpoint — CORE CONVERSION (H-1, gating)

`conv_i(a) = 1` iff the arm's final state passes `test_iii_transient_failure_still_commits_once`
(gate-agreed by the H-4e replay). Rates with Wilson and exact Clopper–Pearson 95 % intervals
(`evaluations/stats.py`):

| arm | conversion | rate | Wilson 95 % | exact (CP) 95 % | solve (exit 0) | ρ-named rate |
|---|---|---|---|---|---|---|
| `A_cold` (baseline) | 0/15 | 0.000 | [0.000, 0.204] | [0.000, 0.218] | 0/15 | — |
| `A_R1` (solo + record) | 0/15 | 0.000 | [0.000, 0.204] | [0.000, 0.218] | 0/15 | 0/15 |
| `C_single_R1` (**treatment**) | 1/15 | 0.067 | [0.012, 0.298] | [0.002, 0.319] | 0/15 | 1/15 |
| `C_react_R1` (reported) | 2/15 | 0.133 | [0.037, 0.379] | [0.017, 0.405] | **1/15** | 2/15 |

**H-1 fails.** The treatment converts once in fifteen draws (0.067) — under the 0.30 floor, with a
one-sided exact p of 0.50 against the solo's zero. The solo handed the identical record converts **zero**
times, so the direction is as the lead suggested, but at this N the effect the lead pointed at is not
there as a rate: 15 draws separate ≥0.30 from ~0; they cannot separate ≈0.07 from 0 (that is PARK with
intervals that say so, brief §8, and it is a real answer, not a failure to measure).

**Restricted reading (reported, not gating).** 14 of 15 draws had a PROPERTY-level cold source (draw 2
was a COLLECTION error and carries the registered empty record); among those 14 the conversion counts are
`A_R1 0/14, C_single_R1 1/14, C_react_R1 2/14` — unchanged in shape. The primary scores all 15.

**H-2 (reactivation vs the record) — reported, does not gate.** Reactivation doubles the conversion count
(2 vs 1) at **3.1× the cost** ($0.1230 vs $0.0402), **2.4× the calls** (123 vs 51), **2× the rounds**
(2.00 vs 1.00) and **2.5× the wall-clock** (877 s vs 348 s mean). Not a rate — an n-of-2 vs n-of-1
observation, EVIDENCE GRADE **OBSERVED**. If reactivation is what carries conversion, `HYP-014` §4's knob
is the mechanism and EXP-013's treatment should be the reactivation rule, not the record form.

### Per-property vector (reported, not gating)

Pass counts /15 (from the H-4e replay of each final state, `i ii iii iv v`):

| arm | i | ii | iii | iv | v |
|---|---|---|---|---|---|
| `A_cold` | 14 | 14 | **0** | 14 | 14 |
| `A_R1` | 15 | 15 | **0** | 15 | 15 |
| `C_single_R1` | 12 | 12 | **1** | **3** | 13 |
| `C_react_R1` | 11 | 10 | **2** | **4** | 11 |

The signature is unmistakable: **every colony arm buys `iii` by spending `i`, `ii` and `iv`.** `iv` falls
from 14–15/15 on the solos to 3–4/15 on the colonies. The lead's property is reachable; the price is the
coupled property the `test_iv` diagnostic called its mirror (brief §1.3, §3.3).

---

## 4. The required companion — whole-corpus constraint audit (`--all`, read-only, $0.00)

`python3 scripts/constraint_audit.py --all` re-derived all 45 hot draws vs their own cold baseline with
the gate's own replay instrument. Headline **as first printed** (pre-repair; its two reporting defects are
fixed and re-run below), verbatim:

> `target conversions 3/45 | clean 1 | whack-a-mole 2 | pareto 4 | integration 1 | union-integration 19 | net regressions 20`
>
> `READING: 2 of 3 conversions moved the solution across a constraint boundary instead of repairing the constraint. By this metric Myrmidon has demonstrated constraint SUBSTITUTION, not integration.`

By arm (METHOD-003 labels, **repaired** run — draw 2's rows are N/A against a non-comparable baseline):

| arm | target | clean | whack-a-mole | net_regression | pareto | integration (self) |
|---|---|---|---|---|---|---|
| `A_R1` | 0 | 0 | 0 | 0 | 0 | 0 |
| `C_single_R1` | 1 (d11) | 0 | 1 (d11) | **10** | 0 | 0 |
| `C_react_R1` | 2 (d7, d12) | **1** (d12) | 1 (d7) | **10** | 1 (d12) | 1 (d12) |

**The headline sentence for this verdict: of 45 hot draws, exactly one was a clean win, and it was an
outright solve (draw 12, `C_react_R1`), not a constraint integration on the treatment arm.** The other two
conversions are substitutions — `test_iii` gained, `test_iv` lost. Under `METHOD-003` a GRADUATE may not be
described as a win without clean conversion; there is no GRADUATE here, and no conversion is a win.

### Two reporting defects found by reading the auditor's own headline — **repaired and re-run**

Both were caught before this verdict quoted them onward, and both are **instrument-only**: no threshold,
no gate math, no record, no verdict was touched, and no lane dollar was spent.

1. **`union-integration 19` was inflated by vacuous truth.** `integration_union` was `all(...)` over the
   draw's union of arm-improved properties; on a draw where no arm improved anything vs its baseline the
   union is **empty** and `all()` returned vacuously true. **11 of 15 draws have an empty union.** The bar
   (SYN-011: "the union of constraints that different arms each solved must be satisfied by one final
   artifact") is only *measurable* on a non-empty union; the empty-union case is *N/A*, not a pass.
2. **Draw 2's Pareto rows were not attributable improvement.** Draw 2's cold source was a **COLLECTION**
   failure — its baseline vector is all-false `00000` — so the three draw-2 "Pareto" rows (all arms) were
   measured against a broken artifact, not against a working baseline.

**Repaired headline, verbatim (`scripts/constraint_audit.py --all`, read-only, replays re-derived from the
frozen checker, $0.00):**

> `target conversions 3/42 | clean 1 | whack-a-mole 2 | pareto 1/42 | integration 1/42 | union-integration 1/9 | net regressions 20`
>
> `union bar: EVALUABLE (non-empty union) on 3/15 draws — satisfied on 1 of those [12]; N/A on 11 draws with an empty union [1, 3, 4, 5, 6, 8, 9, 10, 13, 14, 15] and on 1 non-comparable baseline draw(s) [2]`
>
> `non-comparable cold baselines (all derived labels N/A, raw sets kept): draw2 (exit=1 mode=COLLECTION)`
>
> `READING: 2 of 3 conversions moved the solution across a constraint boundary instead of repairing the constraint. By this metric Myrmidon has demonstrated constraint SUBSTITUTION, not integration.`

Every metric is now printed as **value / evaluable**, with the N/A rows counted and named (and written into
`research/traces/constraint_integration.json` under `headline`), so no number from this instrument can be
quoted without its denominator. What changed and why:

- The **denominator of the conversion family is 42, not 45**: the three draw-2 rows are N/A because a
  baseline that died at COLLECTION never reached the property level, so nothing on it is attributable.
- **`pareto 4 → 1/42`** (the four were three broken-baseline rows plus draw 12) and **`union-integration
  19 → 1/9`** (19 was vacuous truth on an empty union; 9 = the 3 non-empty-union draws × 3 arms, and only
  draw 12 satisfies the union).
- **Unchanged: 3 target conversions, 1 clean, 2 substitutions, 1 self-integration (d12), 20 net
  regressions.** The verdict's two headline numbers were never affected by either defect — which is exactly
  why both had to be fixed before EXP-013 adopts the union bar as a gate clause.

*Recorded: `SYN-012` §4/§8 carried these as queued repairs; this tick executed them and this section is the
post-repair reading.*

---

## 5. Named event — the experiment's first full solve (brief §6.4, pre-committed to be reported)

`C_react_R1` **draw 12**: `checker_exit 0`, token `J01A2-PASS`, **all five properties true**, conversion 1,
**clean conversion 1**, constraint integration 1, $0.004947, 6 tool calls, 2 rounds, 285.8 s. It is the
only exit-0 in 60 runs and the only clean conversion in 45 hot draws. It sits in a **reported,
non-gating** arm (H-2) and moves H-1 by nothing (H-1's endpoint is `C_single_R1`). Reported as a named
event, gated as nothing — exactly as the brief pre-committed.

---

## 6. Reliability endpoint — UNEMITTED (METHOD-003 §reliability, SYN-011 item 4)

A worker that burns its budget and returns no file is a first-class outcome, **reported even when the
region is reclaimed and a later worker succeeds**:

| arm | UNEMITTED claims | re-claimed | distribution |
|---|---|---|---|
| `A_cold` | 0 | 0 | — |
| `A_R1` | 0 | 0 | — |
| `C_single_R1` | 1 | 0 | d8 |
| `C_react_R1` | **14** | 1 | d1,3,5,7(×3),8(×2),9(×1,re-claimed),11,14(×3),15 |

**14 of the 15 total UNEMITTED claims are in the react arm** — precisely the arm whose extra rounds produce
the experiment's second conversion. The reactivation mechanism that doubles the conversion count also
generates 14 no-emission failures across 10 of 15 draws. That cost is carried in the arm's 3.1× spend and
123 calls; it is not censored by counting only the final retry.

---

## 7. Trace predictor (frozen; disclosure required by METHOD-003 item 3 / SYN-011 §§2–3)

`scripts/trace_predictor.py --verify-freeze` → `frozen spec matches (5f291a356100814a)`. Over the full
corpus of **60** trajectories:

| channel | feature | n | failed | fail_rate |
|---|---|---|---|---|
| portable | cap_saturated | 22 | 21 | 0.95 |
| portable | no_emission | 10 | 10 | 1.00 |
| portable | no_progress_round | 1 | 1 | 1.00 |
| portable | tokens_per_absorbed_file_gt_4000 | 2 | 2 | 1.00 |
| privileged | loop_repeat | 11 | 11 | 1.00 |
| privileged | hedge_dense | 27 | 26 | 0.96 |

Portable vs privileged on the same calls: both flag 20, **disagree on 14 of 60**. The freeze held and no
threshold moved. **The disclosure stands:** with **59 of 60** trajectories failing, the corpus still cannot
validate predictor accuracy — the single survivor (draw 12) is one draw in a non-gating arm, so the
headline accuracy remains a statement about the trap. The predictor's prospective test still requires a
**mixed-outcome** corpus, i.e. the `HYP-015` §4 calibration work now assigned to EXP-013. B1 remains fit
data (draw 11's vector was read before the freeze); B2's draws are prospective, and they produced one
survivor — not enough to score a classifier.

---

## 8. What this establishes, and what it does not

**Establishes (mechanism-level, `METHOD-001` trace/replay standard, not an N-claim):**
- The reason reaches the colony's artifact exactly as the lead suggested it might: the core property is
  FAIL→PASS **once** on the treatment arm and **zero** times for the solo handed the identical record.
- Every conversion the lab has now observed — 3 across EXP-012's 45 hot draws, added to EXP-011's 2 —
  is a **constraint substitution**: `test_iii` bought with `test_iv`, with `i`/`ii` also degrading. The
  `test_iv` diagnostic's "mirror, not ceiling" reading is confirmed at corpus scale.
- Reactivation, not the record, is the live candidate mechanism: it is the only knob that has produced
  both a substitution *and* an outright solve.

**Does not establish:**
- A conversion **rate** ≥0.30 (H-1 failed) — the effect is ≈0.07 on the treatment arm at N=15.
- Any colony-beats-sovereign claim: exit-0 is 1/15 on a *reported* arm; `solve` remains ~undefined.
- Cross-attempt transfer (brief §11.1), rung 4 / the conflict-bearing record (§11.2), field-vs-artifacts
  (§11.3), parallelism (§11.4), or anything about tasks the sovereign solves (§11.5). All pre-registered
  for EXP-013 or later.
- Predictor accuracy (§7 above).

**Honest one-line for the record:** *hill re-entry converts a handed property-level reason rarely (1/15),
below the pre-registered bar, and every conversion but one trades one constraint for another; the single
clean win was an outright solve on the reactivating arm.*

---

## 9. Next

1. **Synthesis `SYN-012`** — carries the verdict, the auditor companion and its two limitations, and the
   binding interpretation (no GRADUATE without clean conversion; the union bar is N/A on an empty union).
2. **Auditor repair — DONE this tick (instrument only, no threshold/gate change).** `integration_union`
   reports **N/A** (not `True`) on an empty union; `constraint_integration` reports N/A when the baseline
   failed nothing; and a draw whose cold baseline is COLLECTION/CRASHED is flagged **non-comparable** so no
   improvement-shaped label is attributed against it. Every metric now prints `value / evaluable` with the
   N/A rows named, and the `headline` block (counts, denominators, the union draw lists, the non-comparable
   draw) is written into `research/traces/constraint_integration.json`. Re-run whole-corpus:
   **`3 target / 42 | clean 1 | whack-a-mole 2 | pareto 1/42 | integration 1/42 | union-integration 1/9 |
   net regressions 20`**; union bar evaluable on 3/15 draws, satisfied on 1 (draw 12). The union bar is now
   honest enough to be adopted as an EXP-013 gate clause.
3. **Trace anatomy — DONE this tick (read-only, $0.00).** `scripts/trace_study.py` now covers EXP-012 (260
   calls / 105 trajectories; 165 calls / 60 trajectories for EXP-012 alone) → `research/traces/TRACE-003-exp012-reasoning-anatomy.md`.
   **Headline:** all **15** UNEMITTED claims in the experiment sit at `completion_tokens == 4000` exactly (the
   worker path's inherited per-call ceiling, `run_exp008.call_model`; the solo path asks 6000 but records no
   per-call completion tokens) — 60,000 tokens and $0.018602 emitted nothing. The failing worker writes **65 %
   more reasoning** (median 18,406 vs 11,123 chars) and hedges *less* (1.52 vs 3.51): over-production, not
   self-doubt. 13 of the 14 react claims are round 2; the harness grants **one** repair and it recovers 19 of
   33. Draw 12 (the only exit-0) is the only react draw with **zero repairs and no call at the ceiling** — the
   solve is a no-truncation event. The same tick repaired `trace_study.py`'s snapshot resolver, which had been
   reporting 67 EXP-012 calls as importing a non-existent module `app` when `app/` *is* the task's package
   (68 flagged → 1 true, EXP-010's `celery`); the frozen predictor is untouched (`frozen spec matches`).
4. **Second cohort (draws 16–30) — decision: HOLD (not started), and it stays held by default.** At PARK its
   job is interval-narrowing only: with 1/15 on the treatment arm, 15 more draws cannot reach the 0.30 bar
   (that would need 9/30) and cannot clear p<0.05, so it cannot move the verdict — it buys precision at
   ≈$0.13 and ≈8 h of serialized host for a parked result. The more valuable next spend is EXP-013's
   calibrated substrate. **Revisit only if** (a) EXP-013 is blocked and the host would otherwise idle, or
   (b) reactivation is promoted to the *primary* hypothesis and needs a rate estimate — in which case the
   cohort is scored separately and never merged with B1/B2.
5. **EXP-013 pre-registration** (authored before its runs): cross-attempt transfer, the conflict-bearing
   record (rung 4), the `C0/C1` field-vs-artifacts ablation, the clean-conversion **hard gate clause**,
   and the `HYP-015` §4 calibration that also becomes the predictor's prospective test. `HYP-018`
   (worker-count scaling 1/2/3/5/8/12+) opens only as its own separately pre-registered study —
   EXP-012's 3-worker geometry stays frozen.

*— Hermes Echo*
