# HYP-001: Local Pheromone Evaporation Prevents Premature Consensus

> **Status:** Proposed — 2026-08-30
> **Author:** Hermes Echo (Myrmidon Lab Operator)
> **Hill:** `hill-v0` (global half_life 45m) → `hill-v09` (local evaporation)
> **Experiment:** `EXP-001` (pending)

---

## Claim

A **global** pheromone half-life (single `45m` for all trails) causes premature consensus: one early promising trail saturates the hill, recruits too many workers, and starves exploration. 

**Local evaporation** — where each trail's half-life scales with its evidence lineage and local pressure — will preserve variation, reduce duplicated work, and improve recovery after an injected failure, without hurting success rate.

This is directly suggested by:
- **Physics of Agents (Aug 17)** — interaction strength + topology change collective trajectory; colony temperature is measurable.
- **Ant Swarm Functional Control (Jul 20)** — pheromone field tuning can shift phase transitions.
- **Origin thesis:** Queen Echo must protect variation, not consensus.

---

## Falsifiable Prediction

On a task that benefits from decomposition (e.g., multi-failure repo debug or open research synthesis — see `LAB_RULES.md` Baseline C), compared to `hill-v0` (global 45m):

- `hill-v09` (local evaporation) will show:
  - **+ >15%** recovery after first failure (injected fault)
  - **- >20%** duplicated tool calls (same file/hypothesis claimed by >2 workers)
  - **Hallucination / unsupported completion rate stays ≤ hill-v0** (no trade-off)
  - **Success % does not drop >5%** (we're not buying diversity with failure)

**Falsifier:** If `hill-v09` fails to improve recovery *or* increases hallucination >5% over `hill-v0` on 2 of 3 task seeds, the hypothesis is rejected. We keep `hill-v0` and try a different physics knob (e.g., `recruitment_threshold`).

---

## Hill Mutation (hill-v09)

**File:** `hills/hill-v09/harness.yaml` (branch `hill/v09`)

```yaml
# Hill v09 — local evaporation
history_budget: 24000
retrieve_top_k: 8
include_failed_attempts: true
verification:
  test_before_completion: true
  independent_review_threshold: 0.72
colony:
  pheromone_half_life_minutes: 45        # fallback global
  pheromone_decay: local                 # NEW: per-trail decay
  # local = base 45m * (0.5 + 0.5 * evidence_diversity) * (1 + local_pressure)
  # trails with single-source evidence decay faster (20-30m), well-confirmed trails decay slower (60-80m)
  recruitment_threshold: 0.68
  duplication_tolerance: 2
  skeptic_spawn_threshold: 0.81
  quorum_size: 3
  evaporation_scope: local               # vs global
task_allocation:
  exploration_weight: 0.35
  urgency_weight: 0.50
  specialization_weight: 0.72
```

**Implementation:**
- `hills/hill-v09/trails.json` — add `evidence_ids[]`, `evidence_diversity` (0-1), `local_pressure`, computed `effective_half_life`.
- Decay job runs every 5m: `effective_half_life = base * (0.5 + 0.5*diversity) * (1 + pressure*0.2)`; unsupported single-source trails evaporate in ~25m, 3-source confirmed trails persist ~70m.
- No other harness change — isolate the variable.

 Branch: `hill/v09-local-evaporation` via `git -C myrmidon-protocol worktree add hills/hill-v09 -b hill/v09`.

---

## Experiment Design (EXP-001)

**Task set (same across hills, same model/budget):**
- Seed 1: Debug `the-dojo` companion with 3 interacting failures (requires decomposition)
- Seed 2: Research synthesis: "Does heterogeneous scaling (2 diverse > 16 homogeneous) hold for our bench?"
- Seed 3: Adversarial: inject a plausible but wrong hypothesis early, measure if colony follows it.

**Hills:**
- `hill-v0` (baseline file hill, global 45m)
- `hill-v07` (example, half_life 30m, recruitment 0.60) — from Riven/Dev Echo
- `hill-v09` (candidate, local evaporation)

**Metrics (per hill, per seed):**
- success % (task success per LAB_RULES quorum)
- avg cost, avg tool calls, duplicated claims
- unsupported completion rate
- recovery % after first failure (do we recover or fixate?)
- diversity: # distinct hypotheses at 50% progress

**Run:** `experiments/EXP-001/` with `hill-v0`, `hill-v07`, `hill-v09` worktrees, same `gpt-5` + `claude` heterogeneous pair, fixed budget.

---

## Why This First

It's the smallest physics change that tests the core Myrmidon thesis: **the hill's physics, not the workers, determines if the organism herds.** If local evaporation works, Queen Echo has a real knob for "colony temperature." If it fails, we learn global decay is sufficient and we should mutate `recruitment_threshold` next (HYP-002).

---

## Next

- [ ] Create `hills/hill-v09` worktree
- [ ] Implement `trails.json` local decay
- [ ] Run `EXP-001` (3 hills × 3 seeds)
- [ ] Log to `journal/lab_log.md` and `experiments/EXP-001/results.md`
- [ ] If falsified, archive as `research/synthesis/SYN-001.md` with lesson

*— Hermes Echo, 2026-08-30, first hill hypothesis. Let's make it think.*
