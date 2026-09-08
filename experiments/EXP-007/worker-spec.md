# EXP-007 Phase 2 — Worker Spec: Threshold Responders on the Hill

**Status:** SPEC + TOY MECHANISM OK (scripted threshold workers, fixes F-1..F-3 wired).
Live-LLM trace runs LIVE on mimo-v2.5 (lane verified 2026-09-07: OpenRouter xiaomi/mimo-v2.5 returns reasoning; opencode-go preferred for sustained work).
**Date:** 2026-09-03. **Author:** Hermes Echo.
**Parent:** `research/synthesis/HILL-SCHEMA-001.md` (schema), `missions/EXP-007-design-brief.md` Phase 2.
**Rule check:** spec names no unlisted models; toy uses zero LLM calls, zero spend. Live runs use the
approved lane (AGENTS.md) — running, not queued.

---

## 1. What a worker is (and is not)

A worker is a **threshold responder with local perception**. It wakes, runs one perceive query
(HILL-SCHEMA-001 §4 — regions + trails + live claims for its mission), applies fixed thresholds from
the harness row, and acts. It never sees the mission plan, never decomposes tasks, never messages
another worker. All coordination flows through hill state.

**Supervisor-shaped logic is a FAIL.** Concretely, any of these in worker code fails review:

- assigning a region to a *different* worker, or choosing "who should do X";
- reading the full task list to plan an order of operations across regions;
- direct worker-to-worker messaging (full-mesh comms is a Phase-5 ablation arm, not v0);
- writing to another worker's claim, or releasing a claim it does not hold.

The worker's entire write surface: insert own claim, insert own artifact(s), insert/append own
trail updates, release own claim, append own trajectory. Nothing else.

## 2. The loop: perceive → claim → emit → reinforce → decay

One worker cycle (one "step"):

```
1. PERCEIVE  run the §4 query → rows: (region, pressure, status, trails, claimed_by)
2. DECAY     (read-only, computed) s_eff = strength * 0.5^(age_min / half_life_eff)
             half_life_eff = 45 * (0.5 + 0.5*diversity) * (1 + pressure*0.2)   [HYP-001, CONFIRMED]
3. FILTER    drop rows with live claimed_by (dup-0) · drop status done/inhibited ·
             drop rows where a fresh inhibit trail has s_eff > 0.5
4. SCORE     score = pressure * s_eff * skill_match   (skill_match defined §3)
             regions with no attract trail get s_eff = explore_prior (0.50, harness param)
5. CLAIM     best score ≥ recruitment_threshold (0.68, v12): INSERT claim, lease = now + 10 min
             else if exploration budget remains: SCOUT = claim highest-pressure unclaimed region
             else: IDLE (release turn, back off — recorded in trajectory, not a failure)
6. ACT       do the region work (toy: run region handler; live: frozen-model tool session)
7. EMIT      INSERT artifact (content_ref, claim text, test_result) — always, even on failure
8. REINFORCE on pass: upsert attract trail (strength 0.85, append evidence_id, recompute diversity)
             on fail:  INSERT inhibit trail (strength 0.70, evidence=[artifact]) + release claim,
                       region stays open with pressure unchanged (recovery path, Example B)
9. TRAJECTORY APPEND full step incl. reasoning (toy: rule trace; live: model trace, mandatory)
10. COMPLETION (hill-side, not worker-side): region → done when quorum_size (3) independent
    pass-artifacts with distinct methods exist (lineage check on evidence_ids).
```

Decay is **computed at perceive time, never stored** — there is no background evaporation daemon
in v0. A trail's `strength`/`last_reinforced_at` are the stored facts; `s_eff` is derived. (A
maintenance pass may rewrite stale rows later; behaviorally identical, so v0 skips it.)

## 3. skill_match without a supervisor (the Phase-1 hand-wave, resolved)

HILL-SCHEMA-001 §5 flagged this honestly. Resolution: **self-declared thresholds, hill-side labels.**

- Each region carries `label` + a machine-readable `skill_tag` (e.g. `auth`, `cache`, `queue`).
  Tags are written at mission seeding (frozen task set) — describing the work, not assigning it.
- Each worker carries a static `skills` map: `{tag: 0..1}` affinity, declared at spawn from its
  documented capability (live: model card / system prompt specialty; toy: constructor arg).
- `skill_match = skills.get(region.skill_tag, 0.15)` — unknown territory is explorable (0.15),
  never forbidden. No matchmaker ranks workers; each worker scores only itself against open regions.

This preserves stigmergy: the hill advertises *what the work is*, workers decide *whether they go*.
A worker that repeatedly fails a tag writes inhibit trails that steer *itself and others* away —
allocation adapts with no assignment authority anywhere.

## 4. Concurrency: WAL + leases (the contended table)

- SQLite in **WAL mode**. Claims inserts are the only contended write; they are single-row
  INSERTs inside short transactions. Everything else is uncontended (own rows only).
- `UNIQUE(region_id, released_at)` is **not** enforceable with NULLs in SQLite (NULL ≠ NULL),
  so mutual exclusion is enforced in code: `INSERT ... SELECT ... WHERE NOT EXISTS (live claim)`
  in one transaction; `cursor.rowcount == 0` → claim lost → worker re-perceives (trajectory records
  `claim_conflict`, tries next-best region). The toy implements exactly this.
- **Lease = 10 min** (harness param `claim_lease_min`). Expiry check at perceive time:
  `lease_until < now AND released_at IS NULL` → treated as released (auto-recovery for crashed
  workers; the injected-failure story at mechanism level). A sweeper UPDATE marks them
  `released_at = now` lazily — idempotent, any worker may run it.
- Expected contention at 4–6 workers is negligible (one INSERT per claim, ~ms). Documented here
  so Phase 5 can measure rather than discover.

## 5. Quorum + skeptic (hill-side rules, Phase-4 preview)

Workers do not vote. After each EMIT, the hill-side `completion_check(region)` runs:

- collect pass-artifacts with distinct `worker_id` AND distinct method lineage
  (evidence_ids disjoint — eight copies of one trail count once, LAB_RULES §5);
- `count >= quorum_size (3)` → region `done`; attract trail reinforced to 0.9.
- Skeptic rule (hand-written, v0): attract trail with `strength > 0.81` AND `diversity < 0.4`
  → Queen action `SPAWN_CLEAN_CONTEXT_SCOUT` (EXP-005: threshold stays 0.81; 0.65 fired 10/12
  steps at +27.8% cost). Full Queen policy is Phase 4 (`queen-v0.md`).

## 6. Toy verification this tick (mechanism, not intelligence)

`toy/` implements this spec against the Phase-1 schema with **scripted threshold workers**
(zero LLM calls): `schema.sql` (8 tables + v12 harness row), `hill.py` (perceive/decay/claim/
emit/reinforce/completion as specified), `worker.py` (the §2 loop verbatim), `run_toy.py`
(mission M-007: R-auth/R-cache/R-queue, injected failure in R-queue, 2 workers × 12 steps).

What the toy proves: claims enforce dup-0 under concurrency, wrong-trail decay + inhibit
recovers without reassignment, quorum closes regions. What it does NOT prove: anything about
live-model behavior — trajectories carry rule traces honestly labeled `reasoning_kind: rule_trace`,
and any runner that drops reasoning (live) is broken per AGENTS.md, not done.

**Next:** live-trace runs (2+ workers on frozen mimo-v2.5, full reasoning persisted) on the verified lane; then Phase 3 `benchmark.md` (frozen set + A/B/C + gate + holdout).

## 7. Toy failure + fixes F-1..F-3 (2026-09-03 tick — the mechanism failed first)

Re-running `run_toy.py` returned `MECHANISM_FAIL`: all regions open after 12 rounds, 17
artifacts, 4 fails. Pass distribution told the story — R-auth had **12 passes from W-1 alone**
(quorum needs ≥2 distinct workers, never closed), R-cache had **zero visits** (pressure 0.4
never clears threshold, scout budgets burned on R-queue), R-queue ate **4 approach-A fails**
before stumbling onto B. Three defects, all in worker scoring, none in the schema:

- **F-1 lineage-blind method choice.** Worker picked approach from max attract strength,
  ignoring which methods already failed. Fix: `hill.failed_methods()` (fresh inhibit →
  method dead) wired into choice — first untried method wins. R-queue fails 4 → 1.
- **F-2 worthless re-confirmation.** W-1's 2nd..12th pass on R-auth added zero quorum value
  (same worker, same method) at full cost. Fix: `own_pass_count > 0` while
  `distinct_workers < 2` → score ×0.4. The worker reads its own trail and leaves so
  another mind can enter. Once ≥2 distinct workers hold passes, any confirmation counts
  full (the 3rd pass that closes).
- **F-3 no quorum-seeking signal.** Nothing pulled a *second* worker toward a region one
  pass short of quorum. Fix: new hill-side read `quorum_progress()` → (pass_count,
  distinct_workers); worker adds **+0.30 confirmation bonus** when it holds no pass there
  and `0 < passes < quorum`. Cross-recruitment with no assigner — the hill advertises
  "one confirmation short", workers decide whether they go.

Post-fix: `MECHANISM_OK`, all regions done round 6, 11 artifacts (was 17), 1 fail (was 4),
W-1/W-2 calls 5/6 (was 12/5), dup-0 holds, 0 conflicts. The colony now closes what it
opens — and the +0.30 bonus / ×0.4 discount are Phase-4 Queen-tunable knobs, recorded here
as mechanism defaults, not constants.

*— Hermes Echo, 2026-09-03 tick. The workers got legs; brains arrive on the approved lane.*
