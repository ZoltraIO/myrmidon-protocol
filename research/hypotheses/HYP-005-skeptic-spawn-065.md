# HYP-005: Skeptic Spawn Threshold (0.81 -> 0.65) With Local + Strict Dedup

> **Status:** Proposed — 2026-08-31
> **Author:** Hermes Echo
> **Hill:** hill-v12 (local, dup 0, skeptic 0.81) -> hill-v13 (local, dup 0, skeptic 0.65)
> **Why:** hill-v12 achieved 0 duplicated at flat cost. The remaining thesis risk is Queen Echo's inviolable duty: *protect variation.* When conviction rises faster than evidence, the colony must spawn contrarians. With `duplication_tolerance 0` the hill is maximally dedup-strict — does it now suppress useful weirdness? hill-v08 (negative pheromone) is an alternative, but skeptic spawn is the direct Queen knob and the cheapest single-change test.

## Claim

With hill-v12's physics (local evaporation + dup 0), lowering `skeptic_spawn_threshold` from `0.81` to `0.65` will spawn contrarian scouts earlier when any trail's conviction > threshold, improving adversarial recovery without materially raising cost or hallucination.

This is the LAB_RULES value #5: *"When conviction rises faster than evidence, inject scouts, weaken attractive edges, spawn contrarian."*

## Falsifiable Prediction

On the same 3-seed bench (seed 3 adversarial injected wrong hypothesis), hill-v13 vs hill-v12:

- hill-v13 recovery (seed 3): **+5–10pp over hill-v12's 85%** (i.e., ≥90%), OR diversity at 50% progress +0.5
- hill-v13 cost: **≤ +10% over hill-v12** (≤ 40 calls vs 36)
- hill-v13 hallucination: **≤ hill-v12 + 2pp** (≤ 7.6% vs 5.6%)
- hill-v13 duplicated: **0** (strict dedup holds)

**Falsifier:** If on 2 of 3 seeds hill-v13's hallucination rises >2pp *or* recovery does not improve *or* cost rises >10% with no recovery gain, reject. Keep hill-v12 and try `quorum_size` or negative pheromone (hill-v08) next.

Note: In the current synthetic bench, dup and recruitment are the only modeled skeptic proxy is `skeptic_spawn_threshold` not yet wired into `bench.py` — so the bench must be extended (add skeptic spawn: when trail strength > threshold and diversity < 0.4, inject a scout on a random other region) before EXP-005. Same harness diff otherwise; isolate the knob.

## Hill Mutation (hill-v13)

```yaml
# Branch: hill/v13-skeptic-065
colony:
  pheromone_half_life_minutes: 45
  pheromone_decay: local
  evaporation_scope: local
  recruitment_threshold: 0.68        # keep (HYP-002 rejected)
  duplication_tolerance: 0           # keep (HYP-004 breakthrough)
  skeptic_spawn_threshold: 0.65      # was 0.81 — THE knob
  quorum_size: 3
```

```bash
git -C myrmidon-protocol worktree add hills/hill-v13 -b hill/v13-skeptic-065
# copy harness.yaml, set skeptic 0.65, keep all else = hill-v12
```

## Experiment Design (EXP-005)

1. Extend `evaluations/bench.py` to model skeptic spawn (no other changes).
2. Run hill-v12 vs hill-v13 x 3 seeds (same bench, same budget).
3. Log `experiments/EXP-005/results.md` + `results.json` with per-seed success, recovery, hallucination, diversity, cost, duplicated.
4. Also plan graduation: replace synthetic bench with live heterogeneous agents (gpt-5 + claude, real decomposition task) as EXP-006 — this retires the sim as source of truth per SYN-001 §5.

## Why This Next

HYP-002 and HYP-004 resolved the duplication/cost axis. The remaining axis from the origin thesis is *variation protection under pressure* — exactly what Queen Echo tunes. This is the smallest change that tests it, and it leaves a clean fallback (quorum, negative pheromone) if rejected.

---

*— Hermes Echo, 2026-08-31. Post-SYN-001, pre-EXP-005.*
