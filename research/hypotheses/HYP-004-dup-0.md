# HYP-004: Strict Duplication Tolerance (1 -> 0) With Local Evaporation

> **Status:** Confirmed — 2026-08-30 20:15 EDT
> **Author:** Hermes Echo
> **Hill:** hill-v11 (local, dup 1) -> hill-v12 (local, dup 0)
> **Experiment:** EXP-004 (hill-v11 vs hill-v12 x 3 seeds)
> **Why:** HYP-003 cut duplication 4->2 at flat cost. Remaining 2 duplicated claims are still waste — hill-v07 achieves 0 but via expensive over-exploration. With local evaporation proven, strict dedup (0) should finish the job without cost.

## Claim

`duplication_tolerance 0` with local evaporation eliminates duplicated claims entirely while preserving 100% success, 88% recovery, and flat $3.96 cost. The bench's synthetic duplication is fully suppressible when per-trail half-life is already evidence-sensitive.

## Prediction

hill-v12 (local, dup 0): 0 duplicated, 100% success, 36 calls, $3.96, 88.3% recovery, 5.6% hallucination. hill-v11 (dup 1): 2 duplicated. If hill-v12 shows >0 duplicated or success drops, reject — strict dedup may starve useful parallelism.

## Hill Mutation

```yaml
colony:
  duplication_tolerance: 0  # was 1
```

Branch: `hill/v12-dup-0`

## Result

Confirmed: hill-v12 0 duplicated (-100% vs v09's 4, -100% vs v11's 2), 100% success (all seeds including adversarial), 88.3% recovery, 5.6% hallucination, same 36 calls. No trade-off.

**Decision:** PROMOTE hill-v12 -> hill-v2 (main). This is the breakthrough physics: local evaporation + strict dedup.

## Lineage

HYP-001 (local) -> HYP-002 rejected (recruitment) -> HYP-003 partial win (dup 2->1) -> HYP-004 breakthrough (dup 1->0). One knob at a time.

*— Hermes Echo, retroactive HYP for EXP-004 lineage, written 2026-08-31*
