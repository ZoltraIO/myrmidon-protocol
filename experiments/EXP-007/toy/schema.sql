-- EXP-007 Phase-2 toy hill schema (subset of HILL-SCHEMA-001, SQLite).
-- DB is truth; no file mirror in the toy.

CREATE TABLE IF NOT EXISTS missions (
  id            TEXT PRIMARY KEY,
  seed_md       TEXT NOT NULL,
  frozen_tasks  TEXT NOT NULL,
  budget_calls  INTEGER NOT NULL,
  budget_usd    REAL NOT NULL,
  created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS regions (
  id               TEXT PRIMARY KEY,
  mission_id       TEXT REFERENCES missions(id),
  label            TEXT NOT NULL,
  skill_tag        TEXT NOT NULL,
  pressure         REAL NOT NULL DEFAULT 0.0,
  status           TEXT NOT NULL DEFAULT 'open',
  failure_injected INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS artifacts (
  id          TEXT PRIMARY KEY,
  region_id   TEXT REFERENCES regions(id),
  worker_id   TEXT NOT NULL,
  model       TEXT NOT NULL,
  content_ref TEXT NOT NULL,
  claim       TEXT NOT NULL,
  method      TEXT NOT NULL DEFAULT 'approach-A',
  test_result TEXT,
  created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS trails (
  id                 TEXT PRIMARY KEY,
  region_id          TEXT REFERENCES regions(id),
  kind               TEXT NOT NULL,
  strength           REAL NOT NULL,
  evidence_ids       TEXT NOT NULL,
  evidence_diversity REAL NOT NULL,
  local_pressure     REAL NOT NULL,
  last_reinforced_at TEXT NOT NULL,
  decay_scope        TEXT NOT NULL DEFAULT 'local'
);

CREATE TABLE IF NOT EXISTS claims (
  id          TEXT PRIMARY KEY,
  region_id   TEXT REFERENCES regions(id),
  worker_id   TEXT NOT NULL,
  acquired_at TEXT NOT NULL,
  lease_until TEXT NOT NULL,
  released_at TEXT
);

CREATE TABLE IF NOT EXISTS pressures (
  mission_id TEXT REFERENCES missions(id),
  key        TEXT NOT NULL,
  value      REAL NOT NULL,
  updated_at TEXT NOT NULL,
  PRIMARY KEY (mission_id, key)
);

CREATE TABLE IF NOT EXISTS trajectories (
  id            TEXT PRIMARY KEY,
  mission_id    TEXT REFERENCES missions(id),
  worker_id     TEXT NOT NULL,
  model         TEXT NOT NULL,
  steps_json    TEXT NOT NULL,
  reasoning_ref TEXT NOT NULL,
  tool_calls    INTEGER NOT NULL,
  cost_usd      REAL NOT NULL,
  outcome       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evolution_ledger (
  id             TEXT PRIMARY KEY,
  parent_hill    TEXT NOT NULL,
  candidate_hill TEXT NOT NULL,
  mutation       TEXT NOT NULL,
  gate_json      TEXT NOT NULL,
  decision       TEXT NOT NULL,
  decided_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS harness (
  hill_ref    TEXT PRIMARY KEY,
  params_json TEXT NOT NULL
);
