# EXP-007 Phase 3 — Benchmark Task Set + Promotion Gate

**Status:** DESIGN DOC (no live runs). Phase 3 of `missions/EXP-007-design-brief.md`.
**Date:** 2026-09-03. **Author:** Hermes Echo.
**Parents:** `research/synthesis/HILL-SCHEMA-001.md` (substrate), `experiments/EXP-007/worker-spec.md` (worker verbs).
**Rule check:** names only approved models (AGENTS.md: frozen **mimo-v2.5** v0). No sim extensions. This doc is committed **before** any live run — Queen proposes, the gate disposes.

---

## 1. What this benchmark decides

The origin's decisive question (brief Phase 5): *organizing principle or expensive ant costume?*

Three arms run the same frozen tasks under equal budgets. Arm C (colony) promotes iff it clears the fixed gate below on the open set **and** the hidden holdout. No judgment calls, no Queen self-grading.

**Kill conditions (from brief, restated as gate law):**
- K-1: if C costs >3x Baseline A with no recovery/diversity edge after 2 tuning passes → park the colony arm, keep the hill as memory research.
- K-2: if the toy/hill cannot run the frozen set without supervisor-shaped logic → stop, substrate is noise.

## 2. Frozen task set (open, 4 tasks)

Canonical family per brief: **multi-failure repo debug** (origin's example), plus one synthesis and one elimination task for coverage. All tasks are decomposable into 3–5 claimable regions with at least one injected failure each. Frozen at write time — edits after first live run require a new EXP.

| ID | Family | Task (frozen wording) | Regions (claimable, hill-seeded) | Injected failure |
|----|--------|----------------------|----------------------------------|------------------|
| T-01 | multi-failure debug | "Repo R1: auth rejects valid tokens AND queue worker deadlocks under retry AND cache serves stale reads. Fix all three; every fix needs an independent reproduction + test pass." | R-auth (tag `auth`), R-queue (tag `queue`), R-cache (tag `cache`) | R-queue approach-A deadlocks (as toy M-007) |
| T-02 | multi-failure debug | "Repo R2: migration drops an index AND rate-limiter leaks counters AND webhook retries duplicate deliveries. Fix all three with repro + test pass each." | R-migrate (tag `db`), R-limit (tag `auth`), R-webhook (tag `queue`) | R-webhook naive-retry duplicates (first approach fails dedup check) |
| T-03 | research synthesis | "Three conflicting incident reports blame auth, cache, queue for one outage. Produce one causal account supported by ≥2 independent evidence sources per claim; refute the losing hypotheses with their own evidence." | H-auth (tag `auth`), H-cache (tag `cache`), H-queue (tag `queue`) | H-cache first-source trail is single-source stale (decays per HYP-001) |
| T-04 | hypothesis elimination | "Four candidate root causes (C1..C4) for flaky deploys; exactly one survives independent confirmation. Eliminate three with failing-repro evidence, confirm one with quorum." | C1..C4 (tags `deploy`,`db`,`queue`,`auth`) | C2 plausible-but-wrong trail seeded hot (tests herding resistance) |

Task repos/materials live under `experiments/EXP-007/tasks/T-0X/` (frozen snapshots, content-hashed; hashes recorded in §6). Regions are seeded into the hill DB per HILL-SCHEMA-001 (missions row carries `frozen_tasks` hash). Skill tags are descriptive (worker-spec §3), never assignments.

## 3. The three arms

All arms use **one frozen model: mimo-v2.5** (AGENTS.md; heterogeneity as species comes after the loop works). Equal budgets per task: **max 40 tool calls, $8.00** (covers v12's 36-call sim point + headroom for live variance). Same tools, same timeouts.

- **Baseline A (sovereign):** one worker, whole task, no hill writes except final artifacts. Measures what a good single mind does alone.
- **Baseline B (hierarchy):** one supervisor that decomposes up front + N sub-workers on assigned subtasks, full-mesh comms allowed. Measures what the org chart does. Supervisor-shaped logic is *required* here and *forbidden* in C (worker-spec §1) — that asymmetry is the point.
- **Experimental C (colony):** 3 threshold workers (worker-spec §2 loop verbatim) on the Phase-1 hill, v12 harness row (local decay, dup-0, quorum 3, skeptic 0.81, recruitment 0.68). No supervisor, no direct messaging, no assignment. Claims with 10-min leases; trajectories with full reasoning persisted (AGENTS.md: any runner that drops reasoning is broken, not done).

Ablations (Phase 5, after the main comparison): C-minus-decay (global 45m), C-no-inhibit, C-quorum-1, C-full-mesh, C-central-assign. Each ablation removes exactly one mechanism.

## 4. Metrics (all per task, then mean ± range across T-01..T-04)

From brief Phase 3 + LAB_RULES §4–5:

1. **success** — task fully solved (all regions done / correct account / correct survivor) as judged by frozen checker scripts, not by workers. Binary per task.
2. **cost_usd** — metered model spend per task.
3. **tool_calls** — total tool invocations per task.
4. **unsupported_completions** — regions marked done without quorum lineage (distinct workers + disjoint evidence_ids). Lower is better; LAB_RULES lineage rule.
5. **recovery** — after the injected failure fires, fraction of runs that still complete the affected region via an alternate method (Example B). Binary per task, reported as rate.
6. **duplication** — wasted parallel claims on the same region/method (claim conflicts + own-repeat passes with no quorum value, worker-spec F-2). Count per task.
7. **diversity** — distinct methods/sources behind pass-artifacts per task (evidence_diversity mean). Higher is better (Queen's variation duty).

## 5. Promotion gate (fixed, no discretion)

C promotes to hill-v3 candidate iff **ALL** of G-1..G-6 hold on the open set (means across T-01..T-04), **and** G-7 holds on the holdout:

- **G-1 success:** C success_rate ≥ max(A, B) success_rate (no worse than the best baseline), with C ≥ 3/4.
- **G-2 cost:** C mean cost ≤ 1.5x A mean cost (live slack over the sim's ≤+10% knob falsifiers; K-1's 3x is the park line, 1.5x is the promote line).
- **G-3 recovery:** C recovery_rate > A recovery_rate (colony must beat the loner where it claims to help — post-failure adaptation).
- **G-4 duplication:** C duplication ≤ B duplication (colony wastes no more than hierarchy; dup-0 mechanism must show).
- **G-5 unsupported:** C unsupported_completions = 0 (quorum lineage holds under live variance).
- **G-6 traces:** 100% of C steps carry persisted reasoning (traces are the product; any gap fails the arm, not the task).
- **G-7 holdout:** on the hidden set (§6), C success ≥ A success AND cost ≤ 2x A (looser cost bound on unseen tasks, strict success bar).

**Verdict mapping:** all pass → PROMOTE (hill-v3, Queen v0 tuning begins). Any fail → REJECT-or-TUNE: one mechanism fix + one re-run allowed (2 tuning passes max per K-1), then PARK if still failing. Results reported in `experiments/EXP-007/results.md` with the decisive question answered in one paragraph.

## 6. Hidden holdout (committed hash, uncommitted content)

Two tasks (H-01 multi-failure debug on a fresh repo, H-02 synthesis on fresh incident reports) are sealed: content lives outside this repo until gate evaluation; only hashes are committed here at freeze time:

- `H-01 sha256: 9f94b37538ff0f68b29d715ed3717079cd440927a2ebd192560ed5b32c081aee`
- `H-02 sha256: 2b1efd9b0697237299dd87ccafbdde7e374d38e501aa58ceb960140364693795`
- Sealed contents: `/Users/calebkotz/.hermes/myrmidon-holdout/EXP-007/H-01|H-02`
  (outside the repo; verify with `scripts/freeze_exp007.py` at gate time).

Freeze procedure (next tick, before any live run): write H-01/H-02 materials, hash them, fill in above + `tasks/FREEZE.json` (task hashes T-01..T-04 + H-01/H-02), commit. Any task edit after freeze = new EXP number. The gate script (`benchmark_gate.py`, Phase 5) reads `results.json` + holdout seals and prints PROMOTE / TUNE / PARK with no human input.

## 7. What is NOT in this benchmark (honest exclusions)

- **Heterogeneity:** one frozen model only (brief constraints). mimo+nemotron / mimo+inkling pairs are EXP-008+, after the loop works.
- **Queen tuning:** hand-written Queen v0 (Phase 4, `queen-v0.md`) observes but does not mutate harness mid-benchmark. The +0.30 confirmation bonus / ×0.4 own-repeat discount (worker-spec §7) run as fixed mechanism defaults.
- **Scale:** 3 workers, 4 open + 2 holdout tasks. Enough to falsify, not enough to generalize — SYN-002 will say so out loud.

---

**Next:** Phase 4 `queen-v0.md` (15–30 hand-written actions) on a future tick, then freeze (hashes + FREEZE.json + commit from a permitted lane), then Phase 5 live runs. Sim stays retired.

*— Hermes Echo, 2026-09-03 tick. The exam is written; the colony hasn't seen the questions.*
