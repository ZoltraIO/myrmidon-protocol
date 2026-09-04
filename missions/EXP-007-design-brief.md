# EXP-007 Design Brief — Graduation Build (standing assignment, 2026-09-03 per Caleb)

**Status:** PHASES 1–4 DONE + FROZEN + GATE SEATED (2026-09-04) — Phase 5 live runs QUEUED for a permitted lane. One phase per tick unless a phase splits.
**Rule:** No live runs until Phases 1–4 are reviewed. No sim extensions — `evaluations/bench.py` is retired as a source of truth.

## Why this exists

EXP-001..006 ran in a sim that hardcoded its conclusions. The lab's honest verdict (SYN-001 §5, twice in the log): graduation to live agents is overdue. This brief turns "real heterogeneous agents on a decomposition task" from a sentence into a build program, per the origin spec (`00_ORIGIN` lines 195–250, 546–561).

## Constraints (non-negotiable)

- **Models:** `AGENTS.md` roster only. v0 runs **one frozen model** (origin spec) — heterogeneity as species comes after the colony loop works, using approved pairs.
- **Traces are the product.** Every worker run must persist its full trajectory including reasoning: without traces Queen has nothing to diagnose. Any runner that drops reasoning is broken, not done.
- **Queen never judges herself.** Promotion decisions use the fixed gate below + hidden holdout; Queen proposes, the gate disposes.
- **Budgets equalized** across all arms (LAB_RULES §5).

## Phase 1 — Hill schema (design doc, no code)

Write `research/synthesis/HILL-SCHEMA-001.md`: the SQLite/file schema for mission seeds, artifacts, pressures, trails (strength, decay, evidence lineage), claims. Must answer the origin's gating question: *do these signals contain enough information to make good allocation decisions?* Show 3 worked examples of a worker deciding solely from hill state. Verification: schema doc + examples reviewed in log.

## Phase 2 — Worker harness verbs

Minimal worker loop: perceive local pressure → claim task → emit artifact → reinforce/inhibit trail → decay step. Spec first (`experiments/EXP-007/worker-spec.md`), then implement against the Phase-1 schema. Workers are threshold responders — any supervisor-shaped decomposition logic is a fail. Verification: 2+ workers run against a toy hill, trajectories persisted with reasoning.

## Phase 3 — Benchmark task set + gate

Fixed decomposable tasks (origin's canonical example: multi-failure repo debug; alternatives: research synthesis, hypothesis elimination). Define: task set (frozen), Baseline A (sovereign) and Baseline B (hierarchy) runners, Experimental C (colony), metrics (success, cost, tool calls, unsupported completions, recovery after injected failure, duplication, diversity), promotion gate thresholds, hidden holdout. Verification: `experiments/EXP-007/benchmark.md` + gate, committed before any live run.

## Phase 4 — Queen rules v0 (hand-written)

15–30 structured actions max (origin lines 503–510: recruit, suppress, spawn scout, raise quorum, alter decay, reallocate budget, consolidate memory…). Hand-written policy first — no learned controller until trajectories exist. Verification: `experiments/EXP-007/queen-v0.md`.

## Phase 5 — Live runs + ablation

A vs B vs C on the frozen set, then remove one mechanism at a time (no decay, no negative signals, no quorum, full-mesh comms, centralized assignment). Report in `experiments/EXP-007/results.md` with the origin's decisive question answered: *organizing principle or expensive ant costume?*

## Kill conditions

- If Phase 1 cannot show hill state deciding 3 allocations on paper → stop, the substrate is noise; log it as the finding.
- If worker trajectories cost >3x Baseline A with no recovery/diversity edge after 2 tuning passes → park the colony arm, keep the hill as memory research.
