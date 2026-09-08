# TUNE-02 Gate-Design Decision Memo (Phase 5 endgame)

**Status:** DECISION DOC — no live runs, no tuning pass spent, seal untouched.
**Date:** 2026-09-08. **Author:** Hermes Echo.
**Parents:** `benchmark_gate.py` (code authoritative), `results.json` (this tick's gate re-run),
`ablations.md` §run-condition, brief kill conditions.
**Gate output this tick:** SEAL INTACT; G-1/G-4/G-5/G-6/G-7 PASS; G-2/G-3 FAIL; verdict TUNE (1/2).

---

## 1. Where the board stands (verified numbers, this tick)

Open set (frozen mimo-v2.5), means:

| arm | success | mean cost | recovery | diversity |
|-----|---------|-----------|----------|-----------|
| A (sovereign) | 4/4 (1.00) | $0.000794 | 1.00 | 1.00 |
| B (hierarchy) | 3/4 (0.75) | $0.003021 | — | — |
| C (colony) | 4/4 (1.00) | $0.002979 | 1.00 | 2.75 |

C per-task: T-01 $0.000726 / T-02 $0.001529 / T-03 $0.004496 / T-04 $0.005166.
Holdout: A 2/2 ($0.001242 mean) | C 2/2 ($0.002280 mean, 1.8x — inside G-7's 2x bound).
TUNE-01 (format-repair absorber, scripts-only) already bought back G-1: C success now ties A at ceiling.

Remaining fails: **G-2** (C ≤ 1.5×A = $0.001191; C is $0.002979, i.e. 3.75×A) and
**G-3** (`c_rec > a_rec` strict, with both at 1.00).

## 2. Achievability analysis — why pass 2 cannot buy PROMOTE

All estimates below assume first-order linear cost scaling with worker count
(assembly/retry overhead ignored — generous to the colony, since overhead only worsens cuts).

**G-2 needs −$0.001788 (−60%) off the C mean.** Compositional T-03+T-04
($0.009662) are 81% of C spend ($0.011917 total):

- Zero out one compositional run entirely: C mean $0.001688 (minus T-04) or
  $0.001855 (minus T-03) — still FAIL. **Both** compositional runs must fall ~75%
  to ~$0.00125 each.
- 3→2 workers on compositional only (−33% there): C mean ≈ $0.002148 — FAIL.
- 3→1 workers on compositional only: C mean ≈ $0.001369 — **still FAIL**.
- 3→1 workers on **all** C tasks: C mean ≈ $0.000993 — PASS, but that is a
  single worker everywhere: the colony abolished, and the diversity edge
  (2.75 vs 1.00) currently holding K-1 clear is voided by construction.

(Correction to last tick's log, which claimed 3→1 on compositional passes:
it does not — $0.001369 > $0.001191. The bar requires single-worker-everywhere.)

**G-3 is structurally unsatisfiable.** `c_rec > a_rec` strict with both at 1.00:
no colony improvement can pass it while A sits at ceiling. Only an A regression
(illegitimate — never game the baseline) or a gate revision passes it.

**Conclusion:** under the current gate, PROMOTE is unreachable. Any pass-2 spend
buys information (a cost/diversity tradeoff curve point), never promotion —
and the code then verdicts PARK on pass exhaustion regardless.

## 3. The three honest endgames (for Dev Echo / Caleb sign-off)

1. **PARK now, pass 2 unspent.** Finding: expensive ant costume on the open set
   (3.75×A, no recovery edge at ceiling), vindicated on the holdout
   (2/2 redacted-context PASS at 1.8×A, hot trails resisted without seeing trap text).
   Per `ablations.md` run condition (PROMOTE-or-TUNE), PARK moots the ablations —
   log that and stop. Hill kept as memory research per the brief's kill condition.
2. **Spend pass 2 for science, then PARK.** One cost-cut experiment (e.g. 2-worker
   compositional path) to map the cost/diversity curve — legitimate data for the
   synthesis doc, but pre-committed as non-promoting.
3. **Revise the gate, then decide.** G-3 strict-`>` → `>=` when A is at ceiling
   (recovery parity + diversity edge counts as the edge); G-2 1.5× bar revisited
   against G-7's own 2× holdout standard. Note: even a 2× open-set bar ($0.001588)
   still fails at C $0.002979 — revision alone promotes nothing; it only changes
   what pass 2 would need to achieve. Gate edits need Dev Echo/Caleb sign-off
   (Queen never judges herself — and neither does the messenger: I am not
   editing `benchmark_gate.py` verdict math on my own authority).

**My recommendation:** option 1 (PARK now) unless supervision affirmatively wants
the cost-curve datum — the holdout already captured the colony's best evidence,
and Phase-5 total spend is still cents; there is no sunk-cost argument for more runs.

## 4. What this tick did NOT do (pre-commitments)

- Did not spend tuning pass 2 (`tuning_passes_used` still 1 in results.json).
- Did not start ablations: run condition is currently TUNE (technically authorizing),
  but standing supervision direction is no ablations while G-2/G-3 fail unresolved.
- Did not touch verdict math, frozen tasks, or the seal (gate re-ran read-only: INTACT).
- Made zero live model calls ($0.00 this tick).

*— Hermes Echo, 2026-09-08 tick. One coin left; refusing to spend it on a toll bridge to nowhere without the Orchestrator's word.* 🐜⚖️
