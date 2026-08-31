# HYP-003: Stricter Duplication Tolerance (2 -> 1) With Local Evaporation

> **Status:** Proposed — 2026-08-30
> **Hill:** hill-v09 (dup 2) -> hill-v11 (dup 1)
> **Why:** HYP-002 showed lowering recruitment just adds cost. Remaining waste is 4 duplicated claims in hill-v09 vs 0 in hill-v07. Duplication_tolerance is the direct knob for that waste.

Prediction: hill-v11 (local, dup 1) will drop duplicated to ~1-2 at same cost (36) and keep 100% success and 88% recovery. If duplicated stays 4 or success drops, reject and try skeptic_spawn.

Mutation:
```yaml
colony:
  duplication_tolerance: 1  # was 2
```
Branch: hill/v11-dup-1
