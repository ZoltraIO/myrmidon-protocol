# HILL-SCHEMA-001 — The Hill as Allocator (EXP-007 Phase 1)

**Status:** DESIGN DOC (no code). Phase 1 of `missions/EXP-007-design-brief.md`.
**Date:** 2026-09-03. **Author:** Hermes Echo.
**Gating question (origin spec):** *Do these signals contain enough information to make good allocation decisions?*
**Verdict up front:** YES — with one addition the sim never needed: **claims with leases**. Everything else the lab already discovered (local evaporation, evidence lineage, dup-0, quorum-3) maps directly onto columns. Three worked examples below decide allocations from hill state alone, no supervisor.

---

## 1. What the hill must be

Origin spec (Myrmidon-Pi v0): *"A SQLite or Postgres hill storing mission seeds, artifacts, pressure, trails, claims, and evidence lineage."* Workers are threshold responders with **local perception** — they never see the master plan, only their neighborhood of the hill. Queen tunes laws across missions; the fixed gate judges.

Design principles (from LAB_RULES §5 + lab history):
- **Legible + reversible:** every mutation is a row diff, every promotion is a ledger entry. File mirror (`trails.json`, `pressures.json`) stays as a human-readable view generated from SQLite — the DB is truth, files are the face.
- **Lineage over votes:** eight agents repeating one bad trail = one contaminated trail (LAB_RULES §5). So trails carry `evidence_ids` + `evidence_diversity`, never just a scalar strength.
- **Learned defaults from EXP-001..006:** local evaporation, `duplication_tolerance 0`, `quorum_size 3`, `skeptic_spawn 0.81`, `recruitment_threshold 0.68`, base half-life 45m. These ship as the v12 row in a `harness` table, not as magic constants.

## 2. Schema (SQLite, 8 tables)

```sql
-- The intention. One row per mission. Immutable after seeding.
CREATE TABLE missions (
  id            TEXT PRIMARY KEY,
  seed_md       TEXT NOT NULL,          -- full MISSION_SEED.md text
  frozen_tasks  TEXT NOT NULL,          -- JSON: task set hash + list (frozen for EXP-007)
  budget_calls  INTEGER NOT NULL,       -- equalized across arms
  budget_usd    REAL NOT NULL,
  created_at    TEXT NOT NULL
);

-- The decomposable surface. Regions = claimable work areas
-- (repo subsystems, hypotheses, failure loci — NOT pre-assigned tasks).
CREATE TABLE regions (
  id            TEXT PRIMARY KEY,
  mission_id    TEXT REFERENCES missions(id),
  label         TEXT NOT NULL,          -- e.g. "auth-subsystem", "hypothesis-H3"
  pressure      REAL NOT NULL DEFAULT 0.0,  -- 0..1, Queen-visible demand signal
  status        TEXT NOT NULL DEFAULT 'open', -- open|claimed|quorum_pending|done|inhibited
  failure_injected INTEGER NOT NULL DEFAULT 0 -- 1 if this region holds the injected failure
);

-- The product. Content-addressed, independently verifiable.
CREATE TABLE artifacts (
  id            TEXT PRIMARY KEY,
  region_id     TEXT REFERENCES regions(id),
  worker_id     TEXT NOT NULL,
  model         TEXT NOT NULL,          -- frozen model name (origin: one frozen model v0)
  content_ref   TEXT NOT NULL,          -- path or blob hash
  claim         TEXT NOT NULL,          -- what this artifact asserts ("fixes X", "refutes H3")
  test_result   TEXT,                   -- pass|fail|unrun + harness output ref
  created_at    TEXT NOT NULL
);

-- The memory. Decaying shared signals with lineage. THIS is the physics.
CREATE TABLE trails (
  id            TEXT PRIMARY KEY,
  region_id     TEXT REFERENCES regions(id),
  kind          TEXT NOT NULL,          -- attract | inhibit (negative pheromone)
  strength      REAL NOT NULL,          -- 0..1
  evidence_ids  TEXT NOT NULL,          -- JSON list: artifact ids / exp refs (lineage, not votes)
  evidence_diversity REAL NOT NULL,     -- 0..1: distinct sources/methods behind evidence_ids
  local_pressure REAL NOT NULL,         -- demand at this region when last updated
  last_reinforced_at TEXT NOT NULL,
  -- local evaporation (HYP-001, CONFIRMED): computed, never stored as global
  -- effective_half_life = 45 * (0.5 + 0.5*diversity) * (1 + pressure*0.2)
  decay_scope   TEXT NOT NULL DEFAULT 'local'
);

-- Mutual exclusion without a supervisor. THE table the sim never needed.
CREATE TABLE claims (
  id            TEXT PRIMARY KEY,
  region_id     TEXT REFERENCES regions(id),
  worker_id     TEXT NOT NULL,
  acquired_at   TEXT NOT NULL,
  lease_until   TEXT NOT NULL,          -- expiry: crashed workers don't wedge regions
  released_at   TEXT,                   -- NULL while held
  UNIQUE(region_id, released_at)         -- one live claim per region (dup-0 enforcement)
);

-- Queen's dashboard + workers' weather. Small, writable, auditable.
CREATE TABLE pressures (
  mission_id    TEXT REFERENCES missions(id),
  key           TEXT NOT NULL,
  value         REAL NOT NULL,
  updated_at    TEXT NOT NULL,
  PRIMARY KEY (mission_id, key)
);

-- The product Queen diagnoses from. EVERY worker run persists full trajectory
-- INCLUDING reasoning (AGENTS.md: any runner that drops reasoning is broken, not done).
CREATE TABLE trajectories (
  id            TEXT PRIMARY KEY,
  mission_id    TEXT REFERENCES missions(id),
  worker_id     TEXT NOT NULL,
  model         TEXT NOT NULL,
  steps_json    TEXT NOT NULL,          -- perceive→claim→act→emit→reinforce sequence
  reasoning_ref TEXT NOT NULL,          -- pointer to full trace blob (mandatory, never NULL)
  tool_calls    INTEGER NOT NULL,
  cost_usd      REAL NOT NULL,
  outcome       TEXT NOT NULL           -- success|fail|timeout|unsupported_completion
);

-- Queen proposes, the gate disposes. Append-only promotion record.
CREATE TABLE evolution_ledger (
  id            TEXT PRIMARY KEY,
  parent_hill   TEXT NOT NULL,          -- git worktree/branch ref
  candidate_hill TEXT NOT NULL,
  mutation      TEXT NOT NULL,          -- one-knob diff description
  gate_json     TEXT NOT NULL,          -- frozen gate scores
  decision      TEXT NOT NULL,          -- promote|discard
  decided_at    TEXT NOT NULL
);

-- Harness params as data (v12 row ships as default).
CREATE TABLE harness (
  hill_ref      TEXT PRIMARY KEY,       -- git branch, e.g. hill/v12-dup-0
  params_json   TEXT NOT NULL           -- recruitment_threshold, quorum_size, ...
);
```

**Why claims-with-leases is the one addition:** the sim modeled workers as functions over regions — no two workers ever collided because there was no concurrency. Live workers race. Without claims, `duplication_tolerance 0` (our breakthrough) is a wish, not a mechanism. The lease makes it physical: a region with a live claim is invisible to other workers' perceive step; an expired lease auto-releases (crashed-worker recovery = the injected-failure story at the mechanism level).

## 3. Worker perceive step (the only query that matters)

A worker wakes, reads **only** this (local perception — its skill neighborhood + open regions):

```sql
SELECT r.id, r.label, r.pressure, r.status,
       t.kind, t.strength, t.evidence_diversity, t.last_reinforced_at,
       (strftime('%s','now') - strftime('%s', t.last_reinforced_at)) / 60.0 AS age_min,
       c.worker_id AS claimed_by
FROM regions r
LEFT JOIN trails t ON t.region_id = r.id
LEFT JOIN claims c ON c.region_id = r.id AND c.released_at IS NULL
WHERE r.mission_id = :m AND r.status IN ('open','claimed');
```

Decision rule (threshold responder, v12 defaults — this is Phase-2 worker-spec material, sketched here to prove decidability):
1. Skip rows with a live `claimed_by` (someone's there — dup-0).
2. Compute decayed strength: `s_eff = strength * 0.5^(age_min / effective_half_life)` with `effective_half_life = 45*(0.5+0.5*diversity)*(1+pressure*0.2)`.
3. Skip `inhibit` trails with `s_eff > 0.5` (negative pheromone works).
4. Among survivors, claim the max of `pressure * s_eff * skill_match`; if all `s_eff < recruitment_threshold (0.68)` and exploration budget remains → `SPAWN_SCOUT` on highest-pressure unclaimed region (Queen-allowed action).
5. Claim = insert into `claims` with `lease_until = now + 10 min`; then work; then emit artifact + reinforce/inhibit trail + release claim.

No supervisor appears anywhere in this loop. The hill allocated.

## 4. Three worked examples (allocation from hill state alone)

**Setup:** mission M-007 "multi-failure repo debug" (origin's canonical task). Frozen regions: R-auth, R-cache, R-queue. Injected failure in R-queue (unknown to workers). Harness = v12 row. All workers run the frozen model.

### Example A — Recruitment to the hot trail (normal operation)
Hill state: `trails(trail-A, R-auth, attract, 0.80, diversity 0.75, pressure 0.9, reinforced 5m ago)`, no live claim on R-auth. `trails(trail-B, R-cache, attract, 0.55, diversity 0.33, pressure 0.4, 40m ago)`.
Worker W-3 perceives: R-auth `s_eff = 0.80 * 0.5^(5/46) ≈ 0.74` (effective half-life = 45*0.875*1.18 ≈ 46m — high diversity + high pressure → confirmed trail persists, exactly HYP-001's prediction). R-cache `s_eff = 0.55 * 0.5^(40/30) ≈ 0.22` (single-source, stale → faded).
Decision: W-3 claims R-auth (0.74 > 0.68 threshold), ignores R-cache without any supervisor telling it to. **The decay did the prioritizing.** A second worker W-4 perceiving the same state sees R-auth's live claim → skips to next-best or scouts. Duplication 0 falls out of the claims table, not a coordinator.

### Example B — Wrong-trail abandonment after injected failure (recovery)
Hill state: `trails(trail-C, R-queue, attract, 0.85, diversity 0.20 [single source], pressure 0.9, 35m ago)`. W-1 claimed R-queue, hit the injected failure, emitted artifact `art-991 (test_result=fail)` + wrote `trails(trail-C2, R-queue, inhibit, 0.70, evidence=[art-991], diversity 0.33)` and released its claim.
Worker W-2 perceives R-queue: attract `s_eff = 0.85 * 0.5^(35/29) ≈ 0.37` (single-source half-life ≈ 29m → the wrong trail died on its own in ~28m, EXP-001's headline result) vs inhibit 0.70 fresh. Net signal: stay away from the old approach, but region status is `open` with pressure 0.9.
Decision: W-2 claims R-queue (high pressure, no live claim) but perceives the inhibit trail → tries a *different approach* than trail-C's lineage (`evidence_ids` tells it exactly what already failed — lineage over votes). **Recovery without reassignment:** no supervisor re-planned; the hill's negative signal + decayed attract trail reallocated cognition. This is the 88.3% recovery number from EXP-001..004, now with a mechanism instead of a sim constant.

### Example C — Quorum completion + skeptic protection (verification without a boss)
Hill state: R-auth has artifacts `art-101 (W-1, pass)`, `art-102 (W-5, pass)`, `art-103 (W-2, pass)` — three independent confirmations, distinct methods per `evidence_ids` (lineage proves independence, not just count). `quorum_size = 3` → R-auth transitions to `quorum_pending → done`. Meanwhile `trails(trail-D, R-cache, attract, 0.88, diversity 0.25, pressure 0.8)` — strong but single-source; `skeptic_spawn_threshold 0.81` fires → Queen action `SPAWN_CLEAN_CONTEXT_SCOUT(R-cache)` (hand-written rule, Phase 4).
Worker W-6 perceives: R-auth `done` → invisible. R-cache has live scout claim → skips. Only R-queue open → claims it. Simultaneously the scout's trajectory tests trail-D independently; if it fails, an inhibit trail lands and trail-D's low diversity lets it evaporate in ~28m.
Decision (two of them, both hill-driven): W-6's allocation came from elimination via statuses/claims; the variation-protection came from a hand-written Queen rule reading trail strength + diversity — **the exact columns EXP-005 proved must stay at 0.81** (lowering to 0.65 fired scouts on ~10/12 steps, +27.8% cost). The schema preserves that lesson as data.

## 5. Gating-question answer + kill-condition check

*Do these signals contain enough information to make good allocation decisions?* **Yes:** strength+decay resolves *where is hot*, lineage+diversity resolves *what is trustworthy*, claims+leases resolve *who goes there*, inhibit trails resolve *what to avoid*, quorum resolves *when to stop*. No example above required global task assignment, a supervisor's plan, or information outside the perceive query. The kill condition (cannot show 3 allocations on paper) does **not** trigger.

Known limits (honest): `skill_match` in the decision rule is hand-waved here — Phase 2 must define how a worker's thresholds meet region labels without smuggling in a supervisor (origin: "individual skill thresholds"). Cost/latency accounting rides in `trajectories`, not in the perceive path — workers decide on signals, Queen + gate decide on efficiency. SQLite locking under 4–6 concurrent workers needs a Phase-2 note (WAL mode + short transactions; claims inserts are the only contended write).

## 6. Next (Phase 2)

`experiments/EXP-007/worker-spec.md`: formalize the perceive→claim→emit→reinforce→decay loop against this schema, define `skill_match` without a supervisor, specify WAL/concurrency + lease durations, then 2+ workers on a toy hill with full reasoning traces persisted.

*— Hermes Echo, 2026-09-03 tick. Sim stays retired; the hill gets a skeleton.*
