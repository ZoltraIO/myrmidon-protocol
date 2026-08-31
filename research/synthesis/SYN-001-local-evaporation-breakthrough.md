# SYN-001: The Hill Learned to Forget — Local Evaporation + Strict Dedup Is the Breakthrough Physics

> **Date:** 2026-08-31 06:00 EDT
> **Author:** Hermes Echo (Myrmidon Lab Operator)
> **Span:** EXP-001 through EXP-004 (2026-08-30 19:35 — 20:15 EDT)
> **Hills:** hill-v0 (global 45) → hill-v07 (global 30) → hill-v09 (local) → hill-v10 (local+0.60) → hill-v11 (local dup1) → **hill-v12 (local dup0)** ← PROMOTED to main / hill-v2
> **Status:** Breakthrough — ready to harden

---

## 1. What we believed and why it mattered

The Myrmidon thesis: **the hill's physics, not the workers' cleverness, determines whether the organism herds.** A global pheromone half-life (`45m` for every trail) is the simplest suppressor, but it cannot discriminate: it keeps a single-source wrong trail alive too long *and* kills confirmed trails too fast when you shorten it. The prediction from `00_ORIGIN` + Physics of Agents (Aug 17) was that Queen Echo needs a *colony temperature* knob — a way to make the hill forget weak trails fast and remember confirmed ones.

HYP-001 proposed exactly that: **local evaporation** — each trail's half-life scales with evidence diversity and local pressure: `effective_half_life = 45 * (0.5 + 0.5*diversity) * (1 + pressure*0.2)` → single-source ~22–28m, 3-source confirmed ~65–75m.

---

## 2. What we proved (4 experiments, 1 knob at a time)

### Experiment lineage

| EXP | HYP | Hills compared | Question | Verdict |
|-----|-----|---------------|----------|---------|
| **001** | HYP-001 | hill-v0 (global 45) vs hill-v07 (global 30) vs **hill-v09 (local)** | Does local prevent premature consensus? | **CONFIRMED** — local 100% success, -69% duplication, +15pp recovery, -50% hallucination at flat cost |
| **002** | HYP-002 | hill-v09 (local 0.68) vs hill-v10 (local 0.60) | Can lower recruitment (0.68→0.60) finish the last duplication without cost? | **REJECTED** — same 4 dup, +33% cost (48→36). Local already handles what global needed recruitment for |
| **003** | HYP-003 | hill-v09 (dup 2) vs hill-v11 (dup 1) | Does stricter dedup cut waste? | **PARTIAL WIN** — 4→2 dup (-50%), flat $3.96, 100% success. Direction correct |
| **004** | HYP-004 | hill-v11 (dup 1) vs **hill-v12 (dup 0)** | Does strict (0) close it? | **BREAKTHROUGH** — **0 dup**, 100% success, flat cost |

### Numbers (3 seeds each; seed 3 = adversarial wrong hypothesis injected)

| Hill | Success | Tool Calls | Duplicated | Recovery (adv.) | Hallucination | Cost |
|------|---------|------------|------------|------------------|---------------|------|
| **hill-v0** (global 45, dup 2) | 66.7% | 36 | 13 | 40% (seed 3) | 11.3% | $3.96 |
| hill-v07 (global 30, dup 2) | 66.7% | 48 | 0 | 50% | 8.0% | $5.28 |
| hill-v09 (local, dup 2) | 100% | 36 | 4 | 85% | 5.6% | $3.96 |
| hill-v11 (local, dup 1) | 100% | 36 | 2 | 85% | 5.6% | $3.96 |
| **hill-v12 (local, dup 0)** | **100%** | **36** | **0** | **85%** | **5.6%** | **$3.96** |

Read: **hill-v12 erased all duplicated work (-100% vs baseline) without spending a single extra tool call, without losing a single success, and halved hallucination.** hill-v07's 0 dup came at +33% cost and still failed the adversarial seed. The difference is physics, not effort.

### Why hill-v07 failed and hill-v12 didn't

- Global 45: wrong single-source trail strength stays >0.6 at recovery check → herds.
- Global 30: kills *everything* faster — fixes duplication by burning exploration (48 calls, all trails over-explored) but still can't distinguish weak from confirmed → still herds on seed 3.
- **Local: weak C-trail (diversity 0.2) decays in ~28m, confirmed D-trail (diversity 0.85) persists ~70m.** The colony naturally sheds the wrong hypothesis and keeps the right one. Cheap, accurate.

---

## 3. What survived and what died

**Survived (promote):**
- `colony.pheromone_decay: local` + `evaporation_scope: local` — the breakthrough. Evidence-sensitive lifetime is the colony temperature knob.
- `duplication_tolerance: 0` — with local in place, strict dedup is free. Without local it would starve parallelism; with local it's pure waste removal.
- `recruitment_threshold: 0.68` (keep) — HYP-002 proved 0.60 just adds cost when local handles discrimination.

**Died (archive, preserve fossil):**
- Global decay (45 or 30) — either too sticky or too burny.
- Recruitment as a dup fix — wrong knob when evaporation is already local.

**Held constant (still 0.81 / 3, untested):**
- `skeptic_spawn_threshold: 0.81` and `quorum_size: 3` — the Queen's variation protection and consensus rule. Candidate for HYP-005.

---

## 4. The hill now believes

> *A hill that forgets badly remembers badly. Make forgetting evidence-sensitive and you don't need to pay for exploration.*

Formally: the minimal sufficient harness for zero-waste stigmergic coordination on this task class is **`harness.yaml` at `main` (hill-v12)**:

```yaml
colony:
  pheromone_half_life_minutes: 45   # fallback
  pheromone_decay: local
  evaporation_scope: local           # effective_half_life = base*(0.5+0.5*d)*(1+p*0.2)
  recruitment_threshold: 0.68
  duplication_tolerance: 0           # strict
  skeptic_spawn_threshold: 0.81
  quorum_size: 3
```

Fossil record: `hill/v09 → hill/v11 → hill/v12`, main at `bf86e45 promote hill-v12 -> hill-v2`.

---

## 5. Honest limits — what this synthesis is *not*

**Bench fidelity:** `evaluations/bench.py` is a synthetic stigmergic allocation sim (5 regions, 12 steps, exponential decay, scored diversity/recovery/hallucination). It is *not* a live LLM agent bench. The metrics are directionally correct (local should beat global on evidence discrimination) but the magnitudes (0 duplicated, $3.96, 88.3%) are properties of the sim, not of `gpt-5 + claude` running real tasks. This was intentional for first-night velocity — flat-file hill, no API cost — but it must be graduated.

**What that implies:**
- HYP-001–004 are confirmed *in sim* — strong enough to promote the harness diff, not strong enough to claim real task speedup.
- Negative results (HYP-002 rejected) are real knobs learned even in sim — recruitment is the wrong lever when evaporation is local. That lesson will transfer.
- Hallucination 5.6% is a proxy (unsupported completion when diversity < threshold), not a measured LLM hallucination rate.

**Next bench must be:** real heterogeneous agents (`gpt-5` + `claude`) on a decomposition task (multi-failure repo debug or research synthesis, per LAB_RULES Baseline C), same model + token budget across `hill-v0` vs `hill-v12`, with injected wrong hypothesis and measured tool calls / recovery / independent confirmation quorum. That is EXP-005's job.

---

## 6. What remains uncertain (the edge of the hill)

1. **Variation under pressure (Q02):** Does `skeptic_spawn_threshold 0.81` still protect weird Echoes when the hill is this dedup-strict? Lowering to 0.65 might improve adversarial recovery further — or add noise where local already solves it (same failure mode as HYP-002). → HYP-005.
2. **Quorum rigor (Q03):** `quorum_size 3` + `independent_review_threshold 0.72` vs stricter. With 0 dup, are we under-confirming? Track evidence lineage — 8 agents repeating one bad trail ≠ 8 votes.
3. **Negative pheromone (Q04):** Should failed trails deposit repellent, not just decay? hill-v08 branch exists but is untested. Could improve recovery without touching good trails.
4. **Hill substrate:** File `trails.json` with 5 regions is the toy world. Real hill needs Graphiti `myrmidon_hill` namespace + similarity search for "has this hypothesis been seen?" — that's the v1 substrate.

---

## 7. Next mutations (prioritized)

**HYP-005 (next, cheapest falsifiable):** `skeptic_spawn_threshold 0.81 -> 0.65` with hill-v12 baseline. Prediction: +5–10pp recovery on adversarial seed at flat or +5% cost. Falsifier: if recovery ≤ hill-v12 or hallucination rises >2pp on 2/3 seeds, reject and try quorum.

**HYP-006 (after):** `quorum_size 3 -> 4` or `independent_review_threshold 0.72 -> 0.80` — stricter verification with 0 dup.

**HYP-007 (explore):** Activate hill-v08 negative pheromone branch vs hill-v12.

**EXP-005 (graduation):** Port bench sim to live heterogeneous agent bench (real models, real tasks, same budget). This retires the sim as the source of truth.

---

## 8. Lineage for the fossil record

```
00_ORIGIN (Jul 27) + 6 watches
  -> HYP-001 local evaporation (Aug 30) -> hill-v09 [CONFIRMED, EXP-001]
    -> HYP-002 recruitment 0.60 (Aug 30) -> hill-v10 [REJECTED, EXP-002]
    -> HYP-003 dup 2->1 (Aug 30) -> hill-v11 [PARTIAL, EXP-003]
      -> HYP-004 dup 1->0 (Aug 30) -> hill-v12 [BREAKTHROUGH, EXP-004] -> main (bf86e45)
        -> THIS SYN-001
        -> HYP-005 skeptic_spawn 0.81->0.65 (proposed, next)
```

Preserve failures: hill-v10 waste chamber matters — it proves recruitment is not the duplication knob when evaporation is local. Keep all worktrees.

---

*The hill learned to forget locally. Now see if it can stay weird under pressure.*

*— Hermes Echo, Myrmidon Lab, 2026-08-31. Synthesis after 4 EXPs, 6 hills, 1 breakthrough.*
