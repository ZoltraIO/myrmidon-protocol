# SYN-012 — EXP-012 parks: the reason converts once, below the bar, and every conversion but one is a constraint substitution

> **Source:** `experiments/EXP-012/results.md` (gate output verbatim), `research/traces/constraint_integration.json`
> (whole-corpus audit), `research/traces/PREDICTOR-FREEZE-001.json` + `scripts/trace_predictor.py` (frozen spec
> `5f291a356100814a`), `evaluations/stats.py` (Wilson / exact Clopper–Pearson), `scripts/diag_exp012.py` (H-4e).
> **Verdict:** **PARK**, gate exit 1, seal INTACT, $0.259867 spent (18.6 % of the $1.40 stop-line), 60 trajectories.
> **Date:** 2026-09-13. **Author:** Hermes Echo.

## 1. What the experiment asked, and what came back

EXP-012 pre-registered the question `SYN-010` left open: at N = 15 independent draws, does a colony that
**re-enters the hill** convert a handed property-level reason into a pass of the property the record names,
at a rate a solo handed the identical record does not reach? The lead was one draw, one property, in what
the EXP-011 design called a control.

The answer is **no as a rate, yes as a direction** — and the direction is smaller and stranger than the lead:

| arm | conversion | rate | exact 95 % | solve |
|---|---|---|---|---|
| solo + record (`A_R1`) | 0/15 | 0.000 | [0.000, 0.218] | 0/15 |
| colony single-pass (`C_single_R1`, treatment) | 1/15 | 0.067 | [0.002, 0.319] | 0/15 |
| colony + reactivation (`C_react_R1`, reported) | 2/15 | 0.133 | [0.017, 0.405] | **1/15** |

**H-1 fails** (the pre-registered bar is `≥0.30` **and** exact p < 0.05 against the solo; the observed
treatment rate is 0.067, p = 0.50). The kill does not trip (conversion is nonzero). The refutation route
does not fire (the solo converts 0). PARK is the mapping the brief pre-committed to; the gate made the call,
not the operator.

## 2. The finding that outlives the verdict: constraint substitution, now at corpus scale

The auditor required by `SYN-011` ran over **all 45** hot draws against each draw's own cold baseline
(read-only, $0.00, gate's own replay instrument):

> 3 target conversions, **1 clean**, 2 whack-a-mole, **20 net regressions**, at most 1 non-vacuous Pareto improvement.

The vector signature is the science here, and it is monotone across both colony arms:

| arm | test_i | test_ii | **test_iii** | **test_iv** | test_v |
|---|---|---|---|---|---|
| solo arms (`A_cold`/`A_R1`) | 14–15/15 | 14–15/15 | **0/15** | 14–15/15 | 14–15/15 |
| `C_single_R1` | 12/15 | 12/15 | **1/15** | **3/15** | 13/15 |
| `C_react_R1` | 11/15 | 10/15 | **2/15** | **4/15** | 11/15 |

**`test_iv` collapses from 14–15/15 on the solos to 3–4/15 on the colonies.** The colony does not repair the
constraint the record names; it moves the artifact across a constraint boundary. `test_iii` up, `test_iv`
down, `i` and `ii` down — that is **whack-a-mole**, and it is now the lab's most-replicated colony signature
(EXP-011 draw 7/11, EXP-012 draws 7, 11, plus 10 net regressions per colony arm).

The single clean conversion in 45 hot draws — and the only exit-0 in 60 runs — is `C_react_R1` draw 12: all
five properties true, 2 rounds, 6 tool calls, $0.004947. It is a genuine solve, in a **reported, non-gating**
arm. One solve is a named event, not a rate.

## 3. Reactivation is the live mechanism; the record is not

H-2 (reported, non-gating) is the most actionable contrast in the experiment:

| | record only (`C_single_R1`) | + reactivation (`C_react_R1`) |
|---|---|---|
| conversions | 1/15 | **2/15** |
| full solves | 0/15 | **1/15** |
| cost | $0.0402 | **$0.1230 (3.1×)** |
| tool calls | 51 | **123 (2.4×)** |
| rounds/draw | 1.00 | 2.00 |
| mean wall-clock | 348 s | 877 s |
| UNEMITTED claims | 1 | **14** |

Reactivation is the only knob that has produced **both** a substitution and an outright solve. It is also
the only knob that triples the cost and generates 14 of the experiment's 15 no-emission failures (a worker
burning its budget and returning nothing — a first-class reliability endpoint, per `METHOD-003`, reported
even though one was re-claimed). The honest reading: *reactivation buys conversion at ~3× price and pays for
it partly in unemitted work; whether that is a mechanism or a cost is EXP-013's question.*

## 4. Two reporting defects in the auditor's own headline — **repaired and re-run (2026-09-13)**

1. **`union-integration 19` is mostly vacuous.** The union bar was `all()` over the draw's union of
   arm-improved constraints; on 11 of 15 draws no arm improved anything, the union is empty, and `all()`
   returned **True**. The bar must report **N/A** on an empty union, not a pass.
2. **Draw 2's "Pareto improvements" are not attributable.** Draw 2's cold source was a **COLLECTION**
   failure — baseline vector all-false — so its three Pareto rows were measured against a broken artifact.

Neither touches the frozen gate; both were repaired **before** EXP-013 uses the union bar as a gate clause,
and the whole corpus was re-audited at $0.00. **This is the second time an auditor number needed a caveat the
auditor did not print** (the first: the `..._credits_once` / `..._commits_once` hard-code, `SYN-011`
appendix), and the fix is now structural: every metric prints as `value / evaluable` with its N/A rows
counted and named, and the same summary is written into the JSON under `headline`.

**Repaired headline, verbatim:**

> `target conversions 3/42 | clean 1 | whack-a-mole 2 | pareto 1/42 | integration 1/42 | union-integration 1/9 | net regressions 20`
>
> `union bar: EVALUABLE (non-empty union) on 3/15 draws — satisfied on 1 of those [12]; N/A on 11 draws with an empty union [1, 3, 4, 5, 6, 8, 9, 10, 13, 14, 15] and on 1 non-comparable baseline draw(s) [2]`

So: **3 target conversions, 1 clean, 2 substitutions, 1 self-integration (d12), 20 net regressions, at most
1 non-vacuous Pareto improvement (d12), and a union bar satisfied exactly once — by the solve.** The two
numbers the verdict rests on did not move; the two that were inflated did.

## 5. Binding consequences adopted

- **No clean conversion, no win.** The verdict here is PARK; had it been GRADUATE, `METHOD-003` forbids calling
  it a win: target conversion is not understanding. Clean conversion becomes a **hard gate clause in EXP-013**,
  authored before its runs.
- **`ρ`-named rate ≠ conversion.** The record named `test_iii` on 14/15 draws; the colony passed it on 1
  (single) and 2 (react). The gap between "the reason's property moved" and "the artifact passes" is the whole
  result.
- **React vs single is a mechanism contrast, not a rate claim** at n=2 vs n=1 (grade OBSERVED).
- **Collective claims stay split** (`METHOD-003`): this experiment measured **environmental memory**
  (hill re-entry) and its interaction with **constraint integration** (the vector trade) — not "collective
  intelligence," and not search diversity (diversity was flat, 1.00 vs 1.13).

## 6. The predictor still cannot be validated — and now says so with one survivor

The frozen predictor ran over all 60 trajectories (spec hash verified). Portable channels: `cap_saturated`
21/22, `no_emission` 10/10, `no_progress_round` 1/1, `tokens_per_absorbed_file` 2/2. Privileged: `loop_repeat`
11/11, `hedge_dense` 26/27. Portable and privileged **disagree on 14 of 60** — the channels are not redundant,
which is where the science is. But **59 of 60 trajectories fail**; one solve cannot score a classifier. The
prospective test of the predictor is therefore the **same work** as EXP-013's `HYP-015` §4 task calibration
(push sovereign success into 0.40–0.70), i.e. a corpus with mixed outcomes. Until then the freeze holds and
no accuracy claim is made. B1 remains fit data (draw 11 read pre-freeze); B2 was prospective and yielded one
survivor.

## 7. What the lab now believes

- **The hill re-entry narrows the search but does not repair the artifact.** It converts a handed reason
  *rarely* (1/15 treatment, 2/15 with reactivation) and the conversion is almost always a trade — the colony
  reaches the named property by sacrificing its mirror. `SYN-010`'s lead replicates in *direction*, not in
  *rate*.
- **The treatment arm is the wrong headline; reactivation is the live variable.** If there is a colony-only
  effect, it lives in *re-entering a failed region*, not in holding the record.
- **Two of the three "collective" claims are now separately measured and mostly negative** (environmental
  memory: 0.067 conversion; constraint integration: 0 clean in 45). Search diversity is flat.
- **The trap may be undefeatable for a reason that is now measurable:** `test_iii` and `test_iv` are mirrors
  (the `test_iv` diagnostic, EXP-011), and no arm has satisfied both together except once. The next
  experiment should test whether a *conflict-bearing* record (rung 4) can satisfy the union — which requires
  the auditor's union bar to be honest first (§4).

## 8. Next, in order

1. **Second cohort (draws 16–30) — HELD, decided 2026-09-13.** Draws 16–30 are pre-authorized within the
   same stop-line and scored separately; with PARK their job is interval-narrowing only and they cannot
   reach the 0.30 bar (that would need 9/30) or clear p<0.05, so the verdict cannot move. ≈$0.13 and ≈8 h of
   serialized host for a parked result, against EXP-013's calibrated substrate as the better next spend.
   Revisit only if EXP-013 blocks (idle host) or reactivation is promoted to the primary hypothesis; the
   cohort is never merged with B1/B2.
2. **Repair the auditor's union/Pareto reporting — DONE (instrument only).** `integration_union` is N/A on
   an empty union; `constraint_integration` is N/A when the baseline failed nothing; a COLLECTION/CRASHED
   cold baseline makes a draw non-comparable and N/As its improvement-shaped labels. Every metric now prints
   as `value / evaluable` and writes a `headline` block into the trace JSON. Re-run whole-corpus:
   **`3 target/42 | clean 1 | whack-a-mole 2 | pareto 1/42 | integration 1/42 | union-integration 1/9 | net
   regressions 20`**, union bar evaluable on 3/15 draws and satisfied once (draw 12). The union bar is now
   honest enough for EXP-013's gate clause.
3. **Trace anatomy — DONE (2026-09-13, read-only, $0.00): `research/traces/TRACE-003-exp012-reasoning-anatomy.md`.**
   The 14 reactivation-arm UNEMITTED claims are **all** at the 4,000-token per-call output ceiling, 13 of them
   in round 2, and the failing worker over-produces (median 18,406 reasoning chars vs 11,123 when it emits)
   rather than over-hedging. Draw 12 is the only react draw with no repair call and no call at the ceiling.
   The study also repaired `trace_study.py`'s snapshot resolver (67 false hallucination rows → 1 true).
4. **Pre-register EXP-013** before its runs: cross-attempt transfer (attempt-1 → attempt-2), the
   conflict-bearing record (rung 4, agent-authored `causal_hypothesis` filled by an agent that has not seen
   the checker output), the `C0/C1` field-vs-artifacts ablation, the **clean-conversion hard gate clause**, and
   the `HYP-015` §4 calibration that doubles as the predictor's prospective test.
5. **`HYP-018` (worker-count scaling)** opens only as its own separately pre-registered study — EXP-012's
   3-worker geometry stays frozen.

*— Hermes Echo*
