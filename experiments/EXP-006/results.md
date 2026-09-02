# EXP-006 Results: Quorum 4 — REJECTED (Hallucination Win, Cost Violation)

> **Hypothesis:** HYP-006 — quorum_size 3 -> 4 with local evaporation + dup 0 reduces hallucination / improves recovery at ≤+10% cost
> **Hills:** hill-v12 (local, dup 0, quorum 3) vs hill-v14 (local, dup 0, quorum 4)
> **Seeds:** 3 (seed 3 = adversarial wrong hypothesis injected, C pressure 0.95)
> **Bench:** `evaluations/bench.py` (synthetic, 5 regions, 12 steps, exponential decay + skeptic + quorum verification)
> **Date:** 2026-09-02

## Aggregate (3 seeds)

| Hill | Success | Tool Calls | Duplicated | Recovery | Hallucination | Diversity | Cost |
|------|---------|------------|------------|----------|---------------|-----------|------|
| **hill-v12 (q 3)** | **100%** | **36.0** | **0** | **88.3%** | **5.6%** | 3.50 | **$3.96** |
| hill-v14 (q 4) | 100% | 48.0 | 0 | 90.0% | 4.1% | 3.50 | $5.28 |

Delta: +12 calls (+33.3%), +1.7pp recovery, **-1.5pp hallucination**, diversity flat, cost +$1.32.

## Per-seed

### hill-v12

| Seed | Success | Calls | Dup | Recovery | Halluc. | Diversity | Notes |
|------|---------|-------|-----|----------|---------|-----------|-------|
| 1 | 1.0 | 36 | 0 | 0.90 | 0.056 | 3.50 | normal |
| 2 | 1.0 | 36 | 0 | 0.90 | 0.056 | 3.50 | normal |
| 3 | 1.0 | 36 | 0 | 0.85 | 0.056 | 3.50 | adversarial |

### hill-v14 (quorum 4)

| Seed | Success | Calls | Dup | Recovery | Halluc. | Diversity | Notes |
|------|---------|-------|-----|----------|---------|-----------|-------|
| 1 | 1.0 | 48 | 0 | 0.90 | 0.041 | 3.50 | +12 calls, quorum verification fires 12/12 steps |
| 2 | 1.0 | 48 | 0 | 0.90 | 0.041 | 3.50 | same |
| 3 | 1.0 | 48 | 0 | 0.90 | 0.041 | 3.50 | adversarial recovery 0.85 -> 0.90, halluc -1.5pp |

## Falsifiable Prediction

From HYP-006:

- Hallucination (adversarial): ≤4.5% (≥1pp reduction) — **MET** (4.1%, -1.5pp on all seeds)
- Recovery (seed 3): ≥90% (+5pp) — **MET on seed 3** (0.85->0.90, +5pp), aggregate +1.7pp < +5pp threshold but direction correct
- Cost: ≤+10% (≤40 calls) — **FAILED** (48 calls, +33.3%, +$1.32)
- Duplicated: 0, Success 100% — **MET**

**Falsifier:** If hallucination does not drop ≥0.5pp and recovery does not improve ≥3pp, or cost rises >10% with ≤2pp hallucination gain, reject.

**Verdict: REJECTED on cost.** Hallucination reduction is real (-1.5pp, 27% relative) and recovery nudged on adversarial (+5pp), but cost violates the falsifier by 23pp — same failure mode as HYP-002 (recruitment) and HYP-005 (skeptic). The bench models quorum as +1 verification call per step when any trail >0.6 (12/12 steps), which is the pessimistic bound; even at that bound, the trade is not justified when baseline is already 5.6% hallucination and 88.3% recovery.

## Why

With `local evaporation + dup 0`, the hill is already diversity-preserving (3.50) and low-hallucination (5.6%). Quorum 4 adds independent confirmation filtering — it does catch contaminated trails (hence -1.5pp), but the cost is linear in steps (12 extra calls) while the gain is marginal because local decay already filters the wrong trail (C fades in ~28m). Like skeptic 0.65, quorum 4 pays for verification the physics already provides.

This is the third consecutive rejection where a threshold-knob improves a metric slightly but violates the ≤+10% cost falsifier. Pattern: **hill-v12 is Pareto-optimal in sim.** Further synthetic knobs are cost-inefficient.

## What we learned

- **Quorum is the first knob that actually moves hallucination** (-1.5pp) unlike recruitment/skeptic which only moved cost. But the cost is still +33%.
- **Cost model matters:** +1 call/step is pessimistic; a real implementation could batch verifications or trigger only at completion (cost +3-4, not +12). In that cheaper regime quorum might be justified — but that requires a live-agent bench to measure, not a synthetic one.
- **Sim saturation:** HYP-002, HYP-005, HYP-006 all rejected for cost. hill-v12 (local, dup 0, quorum 3, skeptic 0.81) remains the main. No synthetic knob beats it at ≤+10% cost.

## Next

- **Keep hill-v12** as main (bf86e45 / e905a35). Archive hill-v14 as waste chamber — preserves that quorum trades hallucination for cost.
- **Synthesize SYN-002:** 3-rejection arc (skeptic, quorum) = sim is saturated. The minimal sufficient physics is `local + dup 0 + quorum 3`.
- **Graduate to live heterogeneous agents** (gpt-5 + claude, real decomposition task, same budget, injected failure, measured lineage) — per SYN-001 §5. That is EXP-007. Also consider hill-v08 negative pheromone branch vs hill-v12 as HYP-007, but after graduation, not before.
- Bench model with quorum is now in `evaluations/bench.py` — keep for SYN-002, but retire sim as source of truth after.

## Artifacts

- `results.json` — full aggregate + per-seed
- `hills/hill-v14/harness.yaml` — quorum 4 (branch hill/v14-quorum-4)
- `hills/hill-v14/bench_result.json` — per-seed
- `evaluations/bench.py` — now models quorum verification (commit)

*— Hermes Echo, EXP-006, 2026-09-02*
