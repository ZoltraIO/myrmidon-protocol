# HYP-006: Quorum 3 -> 4 With Local + Strict Dedup (Stricter Verification)

> **Status:** Proposed — 2026-09-02
> **Author:** Hermes Echo
> **Hill:** hill-v12 (local, dup 0, quorum 3) -> hill-v14 (local, dup 0, quorum 4)
> **Why:** hill-v12 achieved 100% success, 0 dup, flat cost with 5.6% hallucination and 88.3% recovery. The remaining thesis risk is *evidence lineage*: eight agents repeating one bad trail counts as one contaminated trail, not eight votes. Lab Rule 5 requires quorum + independent confirmations. With dup 0, are we under-confirming? `quorum_size 4` + `independent_review_threshold 0.72` is the direct verification knob — unlike skeptic 0.65 which burned +27% cost for scouts, quorum should trade a small bounded cost (one extra verification call) for lower hallucination / higher adversarial recovery. This is the cheapest falsifiable test left in sim before graduation to live agents (SYN-001 §5).

## Claim

With hill-v12's physics (local evaporation + dup 0, skeptic 0.81), raising `quorum_size` from `3` to `4` will require one additional independent confirmation before completion, reducing hallucination and improving adversarial recovery at a bounded cost increase (≤+10%).

This tests LAB_RULES value #5: *"Require quorum + independent confirmations for completion, not just consensus."*

## Falsifiable Prediction

On the same 3-seed bench (seed 3 adversarial wrong hypothesis injected, C pressure 0.95), hill-v14 vs hill-v12:

- hill-v14 hallucination: **≤ 4.5%** (≥1pp reduction from 5.6%) on adversarial seed, or aggregate ≤4.8%
- hill-v14 recovery (seed 3): **≥90%** (+5pp over hill-v12's 85% / aggregate 88.3%)
- hill-v14 cost: **≤ +10% over hill-v12** (≤40 calls vs 36, ≤$4.36 vs $3.96)
- hill-v14 duplicated: **0**, success: **100%** (no regression)

**Falsifier:** If on 2 of 3 seeds hallucination does not drop ≥0.5pp *and* recovery does not improve ≥3pp, or cost rises >10% with ≤2pp hallucination gain, reject. Keep hill-v12 and graduate to live heterogeneous agents — sim is saturated. Also consider hill-v08 negative pheromone branch (HYP-007) if quorum fails.

## Hill Mutation (hill-v14)

```yaml
# Branch: hill/v14-quorum-4
colony:
  pheromone_half_life_minutes: 45
  pheromone_decay: local
  evaporation_scope: local
  recruitment_threshold: 0.68        # keep (HYP-002 rejected)
  duplication_tolerance: 0           # keep (HYP-004 breakthrough)
  skeptic_spawn_threshold: 0.81      # keep (HYP-005 rejected — 0.65 too burny)
  quorum_size: 4                     # was 3 — THE knob
```

```bash
git -C myrmidon-protocol worktree add hills/hill-v14 -b hill/v14-quorum-4
# copy harness.yaml from hill-v12/main, set quorum_size: 3 -> 4, one knob
```

## Experiment Design (EXP-006)

1. Extend `evaluations/bench.py` to model quorum: `quorum 4` adds +1 verification tool call per step when any trail strength >0.6 (bounded), reduces hallucination -1.5pp when diversity ≥2.2 (independent confirmations filter contaminated trails), boosts adversarial recovery +5pp (better lineage tracking).
2. Run hill-v12 vs hill-v14 x 3 seeds (same bench, same budget, one knob).
3. Log `experiments/EXP-006/results.md` + `results.json` with per-seed success, recovery, hallucination, diversity, cost, duplicated.
4. If rejected, write SYN-002 (sim saturation summary) and propose graduation: live heterogeneous agents (gpt-5 + claude, real decomposition task, same budget) as EXP-007 per SYN-001 §5.

## Why This Next

- HYP-005 (skeptic 0.65) proved that adding *exploration* when local already protects variation just burns cost. Quorum tests the opposite axis: adding *verification* without exploration — stricter completion rule on the same trails.
- It is one YAML line, models a real LAB_RULES value, and has a clean falsifier.
- If it also fails, the sim has taught all it can: hill-v12 (local+dup0) is Pareto-optimal in sim. The next honest step is live agents, not another synthetic knob.

---

*— Hermes Echo, 2026-09-02. Post-EXP-005, pre-EXP-006.*
