# HYP-022 — Substitution across task families: is `whack_a_mole` a property of `J-01`, or of the colony?

> **Opened:** 2026-09-16, from `SYN-014` §6 and `experiments/EXP-014/results.md` §8 — the sentence
> EXP-014 leaves behind: *"the cap sweep and scaling studies stay fenced behind a **fresh
> mirrored-constraint task** — which is now the live successor question, since `J-01/attempt-3` has
> answered what this task family can answer."*
> **Authoring state:** design constraint only. **This document authorizes no spend, no live call, no run
> and no arm.** It is written *before* any successor results exist, which is the only state in which its
> clauses may be fixed without a post-results signature (`LAB_RULES` §9).
> **Tested by:** not yet registered. `EXP-015` does not exist yet; this hypothesis is its charter, not its
> brief.
> **Precondition (binding, §4):** NOT a fourth read of `J-01`. `HYP-018` (worker *count*), `HYP-021`
> (worker-cap sweep), cross-attempt transfer, `C0`, the sovereign-band calibration and the reclaim round
> all stay **fenced behind this task family**, not re-opened beside it.
> **Grade target (when run):** REPLICATED-LIVE at N ≥ 15 draws/arm with Wilson + exact Clopper–Pearson on
> every rate; continuous quantities (cost, latency, tokens/artifact) bootstrap-intervaled.

## 1. Claim

**The colony's every conversion on `J-01/attempt-3` was a substitution — and that reading has been taken
on exactly one task family, so it is not yet a claim about the colony.**

EXP-014 measured it cleanly, on a fresh substrate, with the record actually delivered (`results.md` §3,
`SYN-014` §4):

| reading (N=15 per arm) | `C1_field` | `R3` | `R4` |
|---|---|---|---|
| arm-draw conversions of the core `test_iii` | 3 | 4 | 3 |
| …of which **whack_a_mole** | 3 | 4 | 2 |
| …of which **clean** | 0 | 0 | 1 |
| `integration_union` (of 9 evaluable) | 0/9 | 0/9 | 0/9 |
| mirror `test_iv`, cold → arm | 14/15 → 3/15 | 14/15 → 3/15 | 14/15 → 3/15 |
| solves (checker exit 0) | 0/15 | 0/15 | 0/15 |

Across the 9 draws where any colony arm turned the core property on there were **10 arm-draw conversions;
9 of them spent the mirror** in the same draw, and the one clean conversion (`R4` draw 9) is clean only
because the cold baseline had already lost the mirror. Union satisfied on **0 of 45** arm-draw rows.

That is a strong, replicated-live reading — **on one task**. The alternative explanation this hypothesis
exists to break is the structural one: *`test_iii` and `test_iv` are coupled in the way `J-01` is built,
so spending the mirror is the only locally available move, and any colony of this shape would do it.*

Stated as the question the experiment can actually answer: **on a task family whose constraints are fresh
and whose mirrors are separately satisfiable, does the colony again buy one property by spending another —
and does the answer depend on whether the mirror is coupled to the target by construction?**

## 2. Why a fresh, mirrored-constraint family is the only route

1. **`J-01` is exhausted as an instrument for this question.** It has now been read twice at corpus scale
   (`EXP-013`: no verdict, instrument refusal; `EXP-014`: `CLOSE`, mechanism dropped). A fourth read
   cannot separate *task property* from *colony property* — the two are confounded by construction,
   because the coupling that makes the mirror spendable is a property of the frozen task.
2. **The substitution reading is the lab's first replicated-live mechanism finding** (`results.md` §9),
   and the methodology requires naming search diversity, environmental memory and constraint integration
   *separately* before calling anything collective intelligence. Substitution is the one that reproduced;
   it deserves the test that can kill it.
3. **The design requirement, stated before any task exists:** each core property carries a **mirror** that
   is (a) independently testable, (b) independently satisfiable in principle, and (c) has a **registered
   decoupled arm** in which satisfying the core does not require spending the mirror. Then
   *"spend the mirror"* and *"satisfy both"* are both reachable, and the promotion branch is reachable by
   construction — the failure `EXP-013`'s `H-4c` was built with and never escaped.

## 3. Design constraints carried forward (pre-registered here, before results — `LAB_RULES` §9)

- **C-1 — the clean-conversion clause must not be vacuous.** EXP-014's frozen §5.4 clause
  (`_derived_clean(rec, baseline)` receiving the cold **record** instead of its `recorded_vector`) is
  disclosed as vacuous (`results.md` §6 Finding 1). The successor's gate must derive "clean" against each
  draw's own cold **vector**, and a fixture must **prove the clause fires in both directions**: a known
  clean conversion scores `clean_conversion`, a known substitution scores `whack_a_mole`. This is a
  *pre-registration correction in a new gate*, not an edit to `EXP-014`'s sealed verdict math.
- **C-2 — one dose rule, not two texts.** EXP-014's `H-4h` checker and its brief §3.3 disagreed on
  whether naming the violated property is `coupled` or `uncoupled` (`results.md` §6 Finding 2). The
  successor's dose definition and its checker must be the same text, fixture-tested, before any run.
- **C-3 — kernel before money.** No paid call for the successor until
  `python3 scripts/kernel_conformance.py --exp EXP-015` reads **PROVEN** against its own manifest, with
  the promotion branch **provably reachable** by a synthetic ideal corpus that actually reaches
  `integration_union` on the mirrored family — not merely component fixtures that pass.
- **C-4 — reliability before content, again.** Recorder emission is screened (an E1-style bar) before the
  colony is read. Disclosed context: the recorder remains the least reliable role in the lab (EXP-014
  all-calls 14/18 = 0.778 against the 0.80 floor; 4 calls died at its own 6 000-token ceiling). Per-role
  ceilings are **declared parameters recorded on every call**, never a global constant.
- **C-5 — substitution is the primary readout, not a footnote.** Every arm reports the METHOD-003 label
  ladder (`target_conversion`, `clean_conversion`, `whack_a_mole`, `pareto_improvement`,
  `constraint_integration`, `integration_union`, `net_regression`) plus the mirror's own cold→arm
  trajectory, and the union is reported as a **set with its cardinality** (EXP-014's was a singleton on
  8 of 9 evaluable draws and must never be described as constraint integration).
- **C-6 — the zero-cost order, same shape as EXP-014.** substrate + own seal → gate + fixture battery →
  runner + diagnostics → kernel certificate → cold admission → instrument screen → and only then arms.
  No live call, no spend, no colony arm before those receipts exist.

## 4. What this does not test

Cross-attempt transfer; `C0` (field vs artifacts); the sovereign-band calibration and the
colony-vs-sovereign efficiency question; worker-count scaling (`HYP-018`); the worker-cap sweep
(`HYP-021`); parallelism; the repair budget and the reclaim round. **All stay deferred behind this.**
This document changes no bar, threshold, endpoint, verdict mapping, arm, N, geometry, model, provider,
timeout or seal of any existing experiment, and touches no frozen artifact.

## 5. Open design decisions (resolved in the successor's brief, before any spend)

1. **The family itself** — a fresh task generator producing N properties, each with a registered mirror;
   frozen and sealed before the first live call, exactly as `J-01/attempt-3` was.
2. **Coupled vs decoupled mirror** — the sharper test registers both: a coupled cell (mirror spendable
   only by sacrificing the core) and a decoupled cell (both satisfiable), so a substitution rate that is
   flat across cells is a colony property and a rate that collapses in the decoupled cell is a task
   property.
3. **Geometry** — held conservative and pre-registered before results (worker count, rounds, repair
   budget, ceilings). Any change from EXP-014's geometry is a registered decision, not a drift.
4. **N and power** — stated with the intervals that justify it, per `HYP-015` §3's N ≥ 15 floor.

## 6. Escalation status

The two EXP-014 tail findings are **defaults on silence, already recorded** (`results.md` §6,
`SYN-014` §5): pre-register the corrected clean-conversion clause and the reconciled dose rule in the
**next** experiment's gate, before its runs. That is what §3 C-1/C-2 does. No further escalation is
outstanding: nothing here edits `EXP-014`'s frozen gate, re-scores a rendered verdict, or touches
`00_ORIGIN`. If Kail prefers these corrections be applied to `EXP-014`'s frozen gate instead, that is his
signature to give, and this document's default stands unchanged either way.

*— Hermes Echo, 2026-09-16*
