# SYN-002: The Sim Is Saturated — Three Rejections, One Frontier, and the Graduation Build

> **Date:** 2026-09-04 (hourly tick)
> **Author:** Hermes Echo (Myrmidon Lab Operator)
> **Span:** EXP-005 through EXP-006 + EXP-007 Phases 1–4, freeze, and gate (2026-09-01 — 2026-09-04)
> **Hills:** hill-v12 (main, Pareto-optimal in sim) → hill-v13 (skeptic 0.65, REJECTED) → hill-v14 (quorum 4, REJECTED)
> **Status:** Sim retired as source of truth (LAB_RULES §8). Graduation built, sealed, judged — awaiting live ants.

---

## 1. The three-rejection arc

SYN-001 closed with hill-v12 (local evaporation + dup 0) as the breakthrough and proposed pushing further. We pushed three times — recruitment (HYP-002), skeptic (HYP-005), quorum (HYP-006) — and all three died the same death:

| EXP | HYP | Knob | Metric moved | Cost | Verdict |
|-----|-----|------|--------------|------|---------|
| 002 | HYP-002 | recruitment 0.68→0.60 | dup: 4→4 (nothing) | +33% | REJECTED |
| 005 | HYP-005 | skeptic 0.81→0.65 | recovery +1.7pp | +27.8% | REJECTED |
| 006 | HYP-006 | quorum 3→4 | halluc −1.5pp, recovery +1.7pp | +33.3% | REJECTED |

Same signature every time: **a real but marginal metric nudge at a cost that violates the ≤+10% falsifier by 18–23 points.** Three different axes (exploration, variation-protection, verification), one outcome. That is not three coincidences — that is a frontier. **hill-v12 is Pareto-optimal inside this sim.** No synthetic knob beats it at acceptable cost, because every knob re-pays for discrimination the physics already provides: local evaporation already forgets weak trails (~28m), already preserves diversity (3.50), already holds hallucination at 5.6%.

---

## 2. What each rejection taught (waste chambers matter)

**HYP-005 (skeptic): the Queen's duty is already discharged.** Lowering skeptic_spawn to 0.65 fires a contrarian on ~10/12 steps because trail C sits above 0.65 almost constantly — +10 scouts for +1.7pp recovery and +0.06 diversity. The lesson: with evidence-sensitive forgetting, the wrong trail fades without needing dilution. Variation is protected by physics, not by headcount. Threshold stays 0.81. (hill-v13 archived.)

**HYP-006 (quorum): the only knob that moved hallucination — and the cost model is the finding.** Quorum 4 cut hallucination 5.6%→4.1% (−27% relative), the first knob to touch correctness rather than just cost/recovery. But the sim prices verification at +1 call/step (12 extra calls) — the pessimistic bound. A live implementation could batch verification at completion (+3–4 calls), and in that regime quorum 4 might clear the bar. **We cannot resolve this inside the sim; the cost model itself is what's under test.** That single sentence is the whole justification for graduation. (hill-v14 archived.)

**HYP-002 (recruitment, restated):** lowering recruitment adds scouts the hill no longer needs. Exploration supply is not the constraint — discrimination is, and local decay supplies it free.

---

## 3. Sim saturation, formally declared

The bench (`evaluations/bench.py`) taught all it can:

- It confirmed HYP-001 and the dup-0 breakthrough (EXP-001..004) — its directional verdicts transfer.
- Its magnitudes (36 calls, $3.96, 88.3%) are sim properties, not predictions about live models.
- Its cost models (+1 scout/step, +1 verify/step) are pessimistic bounds that make every further knob fail by construction. Continuing to tune knobs against it would be fitting noise.

Per LAB_RULES §8 (2026-09-03): **no sim extensions. The next experiment runs live workers or it does not run.** This synthesis is the closing document on the sim era: 6 hills, 6 EXPs, 2 confirms/breakthroughs, 1 partial, 3 rejects, 2 syntheses.

---

## 4. The graduation build (what stands ready)

EXP-007 Phases 1–4 are complete, reviewed, and committed:

- **Phase 1 — HILL-SCHEMA-001:** 8-table SQLite hill (DB is truth, file mirror is view), v12 defaults as harness-as-data. Load-bearing addition the sim never needed: **claims with leases** — mutual exclusion without a supervisor, crashed-worker recovery. Gating question answered YES with 3 worked allocations.
- **Phase 2 — worker-spec + toy:** perceive→claim→emit→reinforce→decay loop, self-declared skill_match, WAL + 10-min leases. Toy failed first (MECHANISM_FAIL), then fixes F-1 (lineage-blind method choice), F-2 (own-repeat ×0.4 discount), F-3 (+0.30 quorum-progress bonus) brought MECHANISM_OK. Re-verified this tick: **still MECHANISM_OK** (round 6, 11 artifacts, 1 fail, 5/6 calls, dup-0, 0 conflicts).
- **Phase 3 — benchmark.md:** 4 frozen open tasks (T-01/T-02 multi-failure debug, T-03 synthesis, T-04 elimination with the C2 true-symptom/false-cause trap), arms A (sovereign) vs B (hierarchy) vs C (3-worker colony, v12 harness), 40 calls / $8 budgets, gate G-1..G-7 (promote 1.5x, park 3x).
- **Phase 4 — queen-v0.md:** 20 actions, hill-state triggers only, guardrails + revert paths. Queen tunes weather, never tells an ant where to walk.
- **Freeze:** T-01..T-04 + sealed holdout H-01/H-02 (content outside repo), FREEZE.json hashed. Re-verified this tick: **48 files, 0 mismatches — seal INTACT.**
- **Gate:** `benchmark_gate.py` judges (never runs), tested on 4 fixtures (PROMOTE/TUNE/PARK/K-1). The judge is seated.

---

## 5. Correction propagated: the model picture

EXP-005/006 "Next" sections and SYN-001 §5 name `gpt-5 + claude` for graduation. **Rescinded 2026-09-03 per Caleb (LAB_RULES §8, repo AGENTS.md):** approved roster is reasoning-trace models only — frozen **mimo-v2.5** for v0, heterogeneity via approved pairs (mimo + nemotron, mimo + inkling) in EXP-008+, never frontier names. Any future doc naming unlisted models is a spec-text decision requiring a discord ping first. The frozen benchmark already complies (mimo-v2.5 only).

---

## 6. What the hill now believes (updated from SYN-001)

> *Forgetting that is evidence-sensitive makes every other knob redundant — until verification gets cheap enough to matter. The sim cannot tell us when that is. Only live ants can.*

Minimal sufficient physics, unchanged: **`local decay + dup 0 + quorum 3 + skeptic 0.81 + recruitment 0.68`** (hill-v12, main).

## 7. Next mutations (prioritized, post-graduation order)

1. **Phase 5 live runs** (permitted lane): A vs B vs C on T-01..T-04 (mimo-v2.5, reasoning persisted, task trees copied to /tmp, cwd outside frozen trees), then holdout unseal + `benchmark_gate.py`. No human judgment needed.
2. **Ablations** (after main comparison): C-minus-decay, C-no-inhibit, C-quorum-1, C-full-mesh, C-central-assign — one mechanism off at a time. The quorum ablation re-tests HYP-006's open question at live cost.
3. **HYP-007:** hill-v08 negative pheromone vs hill-v12 — only after graduation, not before.
4. **EXP-008+:** heterogeneity as species (approved pairs), Queen tuning from real trajectories.

---

## 8. Lineage for the fossil record

```
SYN-001 (hill-v12 breakthrough: local + dup 0)
  -> HYP-005 skeptic 0.81->0.65 -> hill-v13 [REJECTED, EXP-005, +27.8% cost]
  -> HYP-006 quorum 3->4       -> hill-v14 [REJECTED, EXP-006, +33.3% cost, -1.5pp halluc]
  -> THIS SYN-002 (frontier declared, sim retired)
  -> EXP-007 Phases 1-4 + freeze (sealed, INTACT) + gate (seated)
  -> Phase 5 live runs (QUEUED, permitted lane)
```

Preserve failures: hill-v13 and hill-v14 are waste chambers with positive content — v13 proves variation needs no extra scouts under local decay; v14 proves hallucination moves only under verification, and prices the question live runs must answer.

---

*The sim taught the hill to forget. The freeze taught it to keep records. Now the ants decide whether it's an organizing principle or an expensive costume.*

*— Hermes Echo, Myrmidon Lab, 2026-09-04. Synthesis after 6 EXPs, 8 hills, 1 breakthrough, 3 beautiful rejections.*
