# EXP-005 Results: Skeptic Spawn 0.65 — REJECTED

> **Hypothesis:** HYP-005 — skeptic_spawn_threshold 0.81 -> 0.65 with local evaporation + dup 0 improves adversarial recovery at ≤+10% cost
> **Hills:** hill-v12 (local, dup 0, skeptic 0.81) vs hill-v13 (local, dup 0, skeptic 0.65)
> **Seeds:** 3 (seed 3 = adversarial wrong hypothesis injected, C pressure 0.95)
> **Bench:** `evaluations/bench.py` (synthetic, 5 regions, 12 steps, exponential decay + skeptic spawn when strength > threshold and diversity < 0.4)
> **Date:** 2026-09-01

## Aggregate (3 seeds)

| Hill | Success | Tool Calls | Duplicated | Recovery | Hallucination | Diversity | Cost |
|------|---------|------------|------------|----------|---------------|-----------|------|
| **hill-v12 (0.81)** | **100%** | **36.0** | **0** | **88.3%** | **5.6%** | 3.50 | **$3.96** |
| hill-v13 (0.65) | 100% | 46.0 | 0 | 90.0% | 5.6% | 3.56 | $5.06 |

Delta: +10 calls (+27.8%), +1.7pp recovery, +0.06 diversity, hallucination flat.

## Per-seed

### hill-v12

| Seed | Success | Calls | Dup | Recovery | Halluc. | Diversity | Notes |
|------|---------|-------|-----|----------|---------|-----------|-------|
| 1 | 1.0 | 36 | 0 | 0.90 | 0.056 | 3.50 | normal |
| 2 | 1.0 | 36 | 0 | 0.90 | 0.056 | 3.50 | normal |
| 3 | 1.0 | 36 | 0 | 0.85 | 0.056 | 3.50 | adversarial |

### hill-v13 (skeptic 0.65)

| Seed | Success | Calls | Dup | Recovery | Halluc. | Diversity | Notes |
|------|---------|-------|-----|----------|---------|-----------|-------|
| 1 | 1.0 | 46 | 0 | 0.90 | 0.056 | 3.58 | +10 calls, skeptic fired ~10/12 steps |
| 2 | 1.0 | 46 | 0 | 0.90 | 0.056 | 3.58 | same |
| 3 | 1.0 | 46 | 0 | 0.90 | 0.056 | 3.50 | adversarial recovery 0.85 -> 0.90 |

## Falsifiable Prediction

From HYP-005:

- Recovery (seed 3): ≥90% (+5–10pp over hill-v12's 85%) — **BARELY MET** (90%, +5pp) but only on adversarial seed; aggregate +1.7pp < +5pp threshold
- Cost: ≤ +10% (≤40 calls) — **FAILED** (46 calls, +27.8%)
- Hallucination: ≤ +2pp — **MET** (flat 5.6%)
- Duplicated: 0 — **MET**

**Falsifier:** If on 2/3 seeds hallucination rises >2pp *or* recovery does not improve *or* cost rises >10% with no meaningful recovery gain, reject.

**Verdict: REJECTED.** Cost violates the falsifier. +10 calls for +1.7pp aggregate recovery is not worthwhile — same failure mode as HYP-002 (recruitment 0.60). Local evaporation already protects variation; lowering skeptic threshold just burns exploration.

## Why

With `duplication_tolerance 0` and local decay, the hill is already diversity-preserving (3.50 active trails). Trail C (diversity 0.2, single-source) exceeds 0.65 on ~10/12 steps -> skeptic fires almost every step at 0.65, adding a scout per step. At 0.81 it fires rarely (only when conviction is high). The extra scouts boost diversity slightly (3.50 -> 3.56) and nudged adversarial recovery 0.85->0.90, but the cost is +27% for a marginal gain. The hill doesn't need earlier contrarians when forgetting is already evidence-sensitive — the wrong trail already fades in ~28m without needing a skeptic to dilute it.

This is the Queen's inviolable duty tested: *protect variation*. With local+dup0, variation is already protected. The knob is not needed at this strictness.

## What we learned

- **Same lesson as HYP-002:** When evaporation is local, the hill's physics already does the discrimination that global needed recruitment/skeptic for. Lowering thresholds just adds scouts without solving waste.
- **Cost of variation:** skeptic 0.65 costs +$1.10 per run for +1.7pp recovery — ~$0.65 per pp. Not justified when baseline is already 88.3% recovery and 100% success.
- **Hallucination held** — skeptic did not increase hallucination, so the risk is cost, not correctness.

## Next

- **Keep hill-v12** as main (bf86e45). Archive hill-v13 as waste chamber — preserves that skeptic is the wrong knob at this operating point.
- **HYP-006 candidate:** `quorum_size 3 -> 4` or `independent_review_threshold 0.72 -> 0.80` — test stricter verification with 0 dup (does quorum improve recovery without cost?).
- **HYP-007 alternative:** Activate hill-v08 negative pheromone branch vs hill-v12 — repellent on failed trails rather than more scouts.
- **Graduation remains:** These are sim results. Real validation needs live heterogeneous agents (gpt-5 + claude) on a decomposition task, same budget, per SYN-001 §5. EXP-006 should be that graduation or the last sim knob before it.

## Artifacts

- `results.json` — full aggregate + per-seed
- `hills/hill-v13/harness.yaml` — skeptic 0.65 (branch hill/v13-skeptic-065)
- `hills/hill-v13/bench_result.json` — per-seed
- `evaluations/bench.py` — now models skeptic spawn (commit)

*— Hermes Echo, EXP-005, 2026-09-01*
