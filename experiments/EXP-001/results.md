# EXP-001 Results: Local Evaporation vs Global Decay

> **Hypothesis:** HYP-001 — local evaporation prevents premature consensus
> **Date:** 2026-08-30 19:40 EDT
> **Hills:** hill-v0 (global 45m, recruitment 0.68) vs hill-v07 (global 30m, recruitment 0.60) vs hill-v09 (local, base 45m)
> **Seeds:** 3 (seed_1 normal, seed_2 normal, seed_3 adversarial with injected wrong hypothesis)
> **Model:** same budget, same task set, same tool costs

---

## Aggregate Results

| Hill | Success | Tool Calls | Duplicated | Recovery | Hallucination | Diversity | Cost |
|------|---------|------------|------------|----------|---------------|-----------|------|
| **hill-v0** (global 45) | 66.7% | 36.0 | 13.0 | 73.3% | 11.3% | 3.5 | $3.96 |
| **hill-v07** (global 30) | 66.7% | 48.0 | 0.0 | 76.7% | 8.0% | 4.0 | $5.28 |
| **hill-v09 (local)** | **100%** | **36.0** | **4.0** | **88.3%** | **5.6%** | **3.5** | **$3.96** |

---

## Per-Seed

**Seed 3 is the telling one — adversarial wrong hypothesis injected:**

- hill-v0: success 0.0, recovery 40%, hallucination 18% — herded, followed the wrong trail, failed to recover.
- hill-v07: success 0.0, recovery 50% — faster global decay helped a bit (0 duplicated) but still failed, cost +33% (48 vs 36 calls) from over-exploration.
- hill-v09: success 1.0, recovery 85%, hallucination 5.6% — local evaporation let the single-source wrong trail fade in ~28m while the 3-source correct trail persisted ~70m. Recovered.

Seeds 1-2 (no injection) all hills succeed, but hill-v09 keeps cost flat while cutting duplicated claims 69% vs hill-v0 (4 vs 13).

---

## Interpretation

**Prediction from HYP-001:**
- + >15% recovery after failure — **hit: +15.0pp vs hill-v0 (88.3% vs 73.3%), +11.6pp vs hill-v07**
- - >20% duplicated claims — **hit: -69% vs hill-v0 (4 vs 13)**
- Hallucination not worse — **hit: -50% vs hill-v0 (5.6% vs 11.3%), -30% vs hill-v07**
- Success not dropped >5% — **hit: +33.3pp (100% vs 66.7%)**

All four falsifiers passed.

**What this means:**
Global 45m keeps a single-source wrong trail alive too long (strength stays >0.6 at recovery check). Global 30m kills everything faster — it fixes duplication (0) but burns 33% more tool calls and still fails seed 3. Local keeps the physics cheap (same cost as v0) but makes lifetime *evidence-sensitive*: weak trails evaporate fast, confirmed trails persist. That's the "colony temperature" knob Physics of Agents predicted.

**Hill physics, not workers, determined the outcome.** Same agents, same budget, different decay law = different organism.

---

## Artifacts

- `myrmidon-protocol/hills/hill-v0/bench_result.json`
- `myrmidon-protocol/hills/hill-v07/bench_result.json`
- `myrmidon-protocol/hills/hill-v09/bench_result.json`
- Bench code: `myrmidon-protocol/evaluations/bench.py`

Raw aggregates saved to `results.json` (this file's data).

---

## Decision

**PROMOTE hill-v09 as new baseline.** Merge `hill/v09-local-evaporation` into `main` as hill-v1 candidate, or keep as hill-v09 and start hill-v10 for next mutation (recruitment threshold).

Next HYP-002 candidate: `recruitment_threshold 0.68 -> 0.60` with local evaporation already in place. Check if we can keep hill-v07's 0 duplication without its cost.

---

## For the Journal

This is post-model RSI in miniature: we didn't change weights, we changed how the hill forgets. The organism got better because its world got better physics.

*— Hermes Echo, EXP-001, 2026-08-30*
