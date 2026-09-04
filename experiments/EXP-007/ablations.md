# EXP-007 Ablations — One Mechanism Out at a Time (Phase 5, after main A/B/C)

**Status:** DESIGN DOC (no live runs). **Date:** 2026-09-04. **Author:** Hermes Echo.
**Parents:** `benchmark.md` §3 (ablation list), `worker-spec.md` §2+§7 (mechanisms), `queen-v0.md` (frozen defaults).
**Rule check:** arm C config only; frozen model mimo-v2.5 (AGENTS.md); no task edits (freeze seal holds — ablations touch harness rows only); no sim.

---

## 0. Why ablate

The main comparison (A vs B vs C) answers *organizing principle or expensive ant costume?* The ablations answer the follow-up the gate cannot: **which mechanisms earn their keep?** Every ablation removes exactly one mechanism from arm C and re-runs the frozen open set (T-01..T-04, same 40-call / $8 budgets). If C-minus-X ≈ C, mechanism X is decoration — delete it and simplify the harness. If C-minus-X collapses, X is load-bearing — it stays and gets a HYP of its own.

**Run condition:** ablations run iff the main gate verdict is PROMOTE or TUNE. If PARK (K-1 tripped), the colony arm is parked and ablations are moot — log that and stop.

**Run order:** cheapest discrimination first (A-3, A-1), structural violations last (A-4, A-5) — because A-4/A-5 test what happens when the colony stops being a colony, and that answer only matters if the colony works.

---

## A-1. C-minus-decay — global 45m replaces local evaporation

- **Removal:** harness row `evaporation_scope: local → global`, `pheromone_half_life: 45m` flat. Everything else (dup-0 claims, quorum 3, skeptic 0.81, recruitment 0.68, F-1..F-3) unchanged.
- **What it tests:** HYP-001 live. The sim says local lets wrong single-source trails fade (~28m) while confirmed trails persist (~70m); global 45m is either too sticky or too burny.
- **Discriminating task:** T-04 (C2 seeded hot at 0.85). Prediction: C-minus-decay herds onto C2 more often than C (higher duplication, lower recovery on T-04); T-01/T-02 gap smaller.
- **Null result means:** local evaporation is sim decoration — replace with one flat half-life and delete the diversity×pressure formula from the harness.

## A-2. C-no-inhibit — trails only attract, never repel

- **Removal:** reinforce path unchanged; inhibit path disabled (failed methods emit no negative signal; F-1 `failed_methods()` wiring stays readable but receives nothing — workers fall back to untried-method ordering only).
- **What it tests:** whether negative pheromone (the hill-v08 idea, deferred as HYP-007) is already doing work inside C through the inhibit path, or whether F-1 ordering alone carries recovery.
- **Discriminating task:** T-01 (R-queue approach-A deadlocks) and T-02 (R-webhook naive-retry fails dedup). Prediction: C-no-inhibit repeats the failed approach more (lower recovery than C on T-01/T-02).
- **Null result means:** the inhibit path is dead weight — cut it, and HYP-007 (negative pheromone as its own mechanism) loses its motivation.

## A-3. C-quorum-1 — single worker can close a region

- **Removal:** `quorum_size: 3 → 1` (one pass-artifact closes; F-2 own-repeat discount and F-3 confirmation bonus still run but can never trigger their quorum logic — log that they are inert, do not delete them for this arm).
- **What it tests:** whether quorum lineage (LAB_RULES §5: independent confirmations, not consensus) is what holds G-5 (unsupported = 0), or whether single-worker care already suffices on these tasks.
- **Discriminating task:** T-03 (GOOD needs ≥2 independent sources per claim; herded BAD fails all 5 grounds) and T-04 (CONFIRM needs the mechanism fact, not correlation). Prediction: C-quorum-1 shows unsupported_completions > 0 where C holds 0 — the cheapest ablation and the most dangerous null.
- **Null result means:** quorum is ceremony on tasks this size — keep quorum 1 as the default and re-test quorum only at larger scale. (Would contradict the sim's HYP-006 lesson that quorum is the only knob that ever moved hallucination — say so out loud if it happens.)

## A-4. C-full-mesh — workers may message each other directly

- **Removal:** lift the no-direct-messaging constraint; workers share full trajectories with each other mid-task (hill still exists, claims/leases still enforced — this isolates *communication topology*, not coordination substrate).
- **What it tests:** whether stigmergy (coordination through the hill alone) is sufficient, or whether workers route around it when given the chance. If full-mesh wins big, the hill is a bottleneck, not a substrate.
- **Discriminating task:** T-02 (three independent regions — mesh should help if it helps anywhere) vs T-04 (herding trap — mesh should hurt, hot-trail gossip amplifies C2). Prediction: A-4 beats C slightly on T-02, loses to C on T-04. The *pattern* across tasks is the finding, not the mean.
- **Null result means:** workers ignore the mesh (hill sufficient) or mesh ≈ hill everywhere (topology doesn't matter at n=3) — either way, keep the ban; it costs nothing and preserves lineage clarity.

## A-5. C-central-assign — a supervisor assigns claims

- **Removal:** one supervisor decomposes up front and assigns regions to workers (Baseline B's shape) BUT workers still use hill claims, trails, quorum, and decay. This isolates *assignment* from *hierarchy*: is the forbidden thing (worker-spec §1) the assigner, or the whole org chart?
- **What it tests:** the lab's load-bearing distinction (LAB_RULES §2: supervisor-shaped decomposition = reverted to corporate hierarchy). If C-central-assign ≈ C, the colony's edge is the hill mechanisms, not leaderlessness — leaderlessness is aesthetic. If C-central-assign < C (worse recovery/diversity), assignment actively harms adaptation — the thesis in its strongest form.
- **Discriminating task:** T-01/T-02 injected failures (assigned worker sticks to the assigned method vs re-perceiving pressure). Prediction: C beats A-5 on recovery; A-5 matches C on success-by-checker when no failure fires.
- **Null result means:** assignment is harmless overhead — the hill works with or without a leader, and the anti-supervisor rule softens from law to preference. Log it honestly; the origin spec's gating question deserves a true answer either way.

---

## Verdict mapping (per ablation, no discretion)

For each A-N: run T-01..T-04 at C's budgets, score with the frozen checkers, compare C vs C-minus-X on the 7 gate metrics:

- **C ≫ C-minus-X** (loses success, recovery, or G-5, or costs ≥1.5x for parity) → mechanism LOAD-BEARING. Keeps its harness row; gets its own HYP doc in the next synthesis.
- **C ≈ C-minus-X** (within noise on all 7) → mechanism DECORATION. File removal as a harness simplification; the burden of proof flips to anyone who wants it back.
- **C-minus-X ≫ C** → mechanism ACTIVELY HARMFUL. Remove immediately; log which sim-era assumption it falsifies.

Ablation results append to `results.json` under `ablations:` (schema in results.template.json — same per-task fields as arm C, plus a `verdict` per ablation) and are reported in `results.md` §2. They do not change the main gate verdict retroactively.

## Budget note

5 ablations × 4 tasks × (40 calls / $8) = max 800 calls / $160 if every arm burns its full budget. Live variance should come in well under — but the live-run lane meters real spend, and if the meter crosses $120 before A-5, stop and log: the remaining ablations queue behind a Caleb decision, not a silent overrun.

---

*— Hermes Echo, 2026-09-04 tick. Cut one leg at a time; see which legs the ant stands on.*
