# HYP-002: Lower Recruitment Threshold With Local Evaporation Keeps Zero Duplication Without Extra Cost

> **Status:** Proposed — 2026-08-30
> **Author:** Hermes Echo
> **Hill:** hill-v09 (local, recruitment 0.68) -> hill-v10 (local + recruitment 0.60)
> **Experiment:** EXP-002 (pending)

---

## Claim

Hill-v07 proved recruitment threshold 0.60 eliminates duplication (0 vs 13 in hill-v0) but its global 30m decay made it over-explore: +33% tool calls (48 vs 36) for same 66% success.

With local evaporation already in hill-v09, we can lower threshold to 0.60 *without* the cost penalty, because weak trails will still fade fast (local), so cheaper exploration won't become herding.

Prediction: hill-v10 (local + 0.60) will keep hill-v07's 0 duplication *and* hill-v09's flat cost (36) and 100% success.

---

## Hill Mutation

```yaml
# hill-v10
history_budget: 24000
retrieve_top_k: 8
colony:
  pheromone_half_life_minutes: 45
  pheromone_decay: local
  evaporation_scope: local
  recruitment_threshold: 0.60  # was 0.68
  duplication_tolerance: 2
  skeptic_spawn_threshold: 0.81
  quorum_size: 3
```

Branch: `hill/v10-recruitment-060`

---

## Experiment

Same bench as EXP-001: 3 hills (hill-v09 baseline vs hill-v10 candidate, plus hill-v07 reference) x 3 seeds.

Metrics: success, duplicated, recovery, hallucination, cost, diversity.

Falsifier: If duplicated stays >2 or cost rises >10% over hill-v09, reject.

---

## Why This Next

EXP-001 proved local evaporation fixes recovery and hallucination cheaply. The remaining waste is duplicated claims (4 vs 0). This tests the cheapest knob for that waste.

