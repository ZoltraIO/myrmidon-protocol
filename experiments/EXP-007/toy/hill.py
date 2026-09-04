"""Hill substrate for EXP-007 Phase-2 toy. Implements worker-spec.md sections 2/4/5.

Mechanism only: scripted threshold responders, zero LLM calls. Decay is computed
at perceive time (spec section 2, step 2) -- never stored, no background daemon.
"""
import json
import sqlite3
import time
import uuid

BASE_HALF_LIFE = 45.0  # minutes, v12 default


def utc_now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def effective_half_life(diversity, pressure):
    """HYP-001 local evaporation (CONFIRMED EXP-001): per-trail half-life."""
    return BASE_HALF_LIFE * (0.5 + 0.5 * diversity) * (1.0 + pressure * 0.2)


def decayed_strength(strength, age_min, diversity, pressure):
    hl = effective_half_life(diversity, pressure)
    return strength * (0.5 ** (age_min / hl))


class Hill:
    def __init__(self, db_path):
        self.db = sqlite3.connect(db_path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL;")

    def load_harness(self, hill_ref="hill/v12-dup-0"):
        row = self.db.execute(
            "SELECT params_json FROM harness WHERE hill_ref = ?", (hill_ref,)
        ).fetchone()
        return json.loads(row["params_json"])

    def sweep_expired_leases(self, lease_min):
        """Lazy lease sweeper (spec section 4): any worker may run, idempotent."""
        self.db.execute(
            """UPDATE claims SET released_at = ?
               WHERE released_at IS NULL
               AND (julianday(?) - julianday(lease_until)) * 1440.0 > 0""",
            (utc_now(), utc_now()),
        )
        self.db.commit()

    def perceive(self, mission_id):
        """The only query that matters (HILL-SCHEMA-001 section 4)."""
        self.sweep_expired_leases(10)
        rows = self.db.execute(
            """SELECT r.id, r.label, r.skill_tag, r.pressure, r.status,
                      r.failure_injected,
                      t.id AS trail_id, t.kind, t.strength,
                      t.evidence_ids, t.evidence_diversity,
                      t.local_pressure, t.last_reinforced_at,
                      (julianday('now') - julianday(t.last_reinforced_at)) * 1440.0
                        AS age_min,
                      c.worker_id AS claimed_by
               FROM regions r
               LEFT JOIN trails t ON t.region_id = r.id
               LEFT JOIN claims c ON c.region_id = r.id AND c.released_at IS NULL
               WHERE r.mission_id = ? AND r.status IN ('open','claimed')""",
            (mission_id,),
        ).fetchall()
        # Group trails per region.
        regions = {}
        for row in rows:
            d = dict(row)
            rid = d["id"]
            regions.setdefault(rid, {"region": d, "trails": []})
            if d["trail_id"] is not None:
                regions[rid]["trails"].append(d)
        return regions

    def try_claim(self, region_id, worker_id, lease_min=10):
        """Mutual exclusion in one transaction (spec section 4).

        Returns True on claim acquired, False on conflict (rowcount == 0 path).
        """
        cid = "claim-%s" % uuid.uuid4().hex[:8]
        now = utc_now()
        cur = self.db.execute(
            """INSERT INTO claims (id, region_id, worker_id, acquired_at,
                                   lease_until, released_at)
               SELECT ?, ?, ?, ?,
                      datetime('now', '+%d minutes'), NULL
               WHERE NOT EXISTS (
                 SELECT 1 FROM claims
                 WHERE region_id = ? AND released_at IS NULL
                   AND datetime(lease_until) > datetime('now')
               )""" % lease_min,
            (cid, region_id, worker_id, now, region_id),
        )
        self.db.commit()
        if cur.rowcount == 0:
            return False
        self.db.execute(
            "UPDATE regions SET status='claimed' WHERE id=?", (region_id,)
        )
        self.db.commit()
        return True

    def release_claim(self, region_id, worker_id):
        self.db.execute(
            """UPDATE claims SET released_at = ?
               WHERE region_id = ? AND worker_id = ? AND released_at IS NULL""",
            (utc_now(), region_id, worker_id),
        )
        self.db.execute(
            """UPDATE regions SET status='open' WHERE id=?
               AND status='claimed'""",
            (region_id,),
        )
        self.db.commit()

    def emit_artifact(self, region_id, worker_id, claim_text, method,
                      test_result):
        aid = "art-%s" % uuid.uuid4().hex[:8]
        self.db.execute(
            """INSERT INTO artifacts
               (id, region_id, worker_id, model, content_ref, claim,
                method, test_result, created_at)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (aid, region_id, worker_id, "toy-scripted", "toy://%s" % aid,
             claim_text, method, test_result, utc_now()),
        )
        self.db.commit()
        return aid

    def reinforce(self, region_id, artifact_id, passed, pressure,
                  trail_counter):
        """Pass -> attract upsert; fail -> inhibit insert (spec section 2)."""
        now = utc_now()
        if passed:
            existing = self.db.execute(
                "SELECT id, evidence_ids FROM trails WHERE region_id=? "
                "AND kind='attract'",
                (region_id,),
            ).fetchone()
            if existing:
                ev = json.loads(existing["evidence_ids"]) + [artifact_id]
                div = min(1.0, len(set(ev)) / 4.0)
                self.db.execute(
                    "UPDATE trails SET strength=0.85, evidence_ids=?, "
                    "evidence_diversity=?, local_pressure=?, "
                    "last_reinforced_at=? WHERE id=?",
                    (json.dumps(ev), div, pressure, now, existing["id"]),
                )
            else:
                self.db.execute(
                    "INSERT INTO trails VALUES (?,?,?,?,?,?,?,?,?)",
                    ("trail-%s" % trail_counter, region_id, "attract", 0.85,
                     json.dumps([artifact_id]), 0.33, pressure, now, "local"),
                )
        else:
            self.db.execute(
                "INSERT INTO trails VALUES (?,?,?,?,?,?,?,?,?)",
                ("trail-%s" % trail_counter, region_id, "inhibit", 0.70,
                 json.dumps([artifact_id]), 0.33, pressure, now, "local"),
            )
        self.db.commit()

    def completion_check(self, region_id, quorum_size=3):
        """Hill-side quorum (spec section 5): distinct workers + disjoint lineage."""
        passes = self.db.execute(
            "SELECT id, worker_id FROM artifacts WHERE region_id=? "
            "AND test_result='pass'",
            (region_id,),
        ).fetchall()
        workers = set(p["worker_id"] for p in passes)
        # Toy lineage: every artifact id is unique evidence, so disjointness holds
        # by construction; the check that matters is count + worker distinctness.
        if len(passes) >= quorum_size and len(workers) >= 2:
            self.db.execute(
                "UPDATE regions SET status='done' WHERE id=?", (region_id,)
            )
            self.db.commit()
            return True
        return False

    def quorum_progress(self, region_id):
        """Hill-state quorum progress: (pass_count, distinct_workers).

        Fix F-3: workers read how close a region is to quorum and whether
        their own confirmation would advance it. Pure hill state -- the
        worker applies a fixed threshold rule, no assignment anywhere.
        """
        passes = self.db.execute(
            "SELECT worker_id FROM artifacts WHERE region_id=? "
            "AND test_result='pass'",
            (region_id,),
        ).fetchall()
        return len(passes), len(set(p["worker_id"] for p in passes))

    def live_claims(self, region_id):
        rows = self.db.execute(
            "SELECT worker_id FROM claims WHERE region_id=? "
            "AND released_at IS NULL",
            (region_id,),
        ).fetchall()
        return [r["worker_id"] for r in rows]

    def own_pass_count(self, region_id, worker_id):
        """Pass artifacts this worker already emitted in this region.

        Used for the lineage-diversity discount (worker-spec fix F-2): a
        re-confirmation by the same worker adds zero evidence diversity,
        so its marginal quorum value is lower. Pure hill state, no
        supervisor -- the worker reads its own trail.
        """
        row = self.db.execute(
            "SELECT COUNT(*) c FROM artifacts WHERE region_id=? "
            "AND worker_id=? AND test_result='pass'",
            (region_id, worker_id),
        ).fetchone()
        return row["c"]

    def failed_methods(self, region_id, max_age_min=60.0):
        """Methods with a still-fresh inhibit trail in this region.

        Fix F-1: method choice reads lineage (which approaches already
        failed), not just max attract strength. A method whose inhibit
        has decayed below 0.5 is retryable again.
        """
        rows = self.db.execute(
            "SELECT a.method, t.strength, t.evidence_diversity, "
            "t.local_pressure, "
            "(julianday('now') - julianday(t.last_reinforced_at)) * 1440.0 "
            "AS age_min FROM trails t JOIN artifacts a "
            "ON a.id IN (SELECT value FROM json_each(t.evidence_ids)) "
            "WHERE t.region_id=? AND t.kind='inhibit'",
            (region_id,),
        ).fetchall()
        failed = set()
        for r in rows:
            s_eff = decayed_strength(r["strength"], r["age_min"] or 0.0,
                                     r["evidence_diversity"],
                                     r["local_pressure"])
            if s_eff > 0.5:
                failed.add(r["method"])
        return failed
