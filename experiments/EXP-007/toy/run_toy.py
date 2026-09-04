"""EXP-007 Phase-2 toy run: mission M-007, 2 scripted workers, 3 regions.

R-queue holds the injected failure: approach-A always fails there, approach-B
passes (workers switch method on a fresh inhibit trail -- spec Example B).
Quorum = 3 passes by >= 2 distinct workers closes a region.

Run: python3 run_toy.py  (from experiments/EXP-007/toy/)
"""
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hill import Hill, utc_now  # noqa: E402
from worker import Worker  # noqa: E402

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hill.db")
HARNESS_V12 = {
    "pheromone_decay": "local",
    "evaporation_scope": "local",
    "recruitment_threshold": 0.68,
    "quorum_size": 3,
    "duplication_tolerance": 0,
    "skeptic_spawn_threshold": 0.81,
    "claim_lease_min": 10,
    "base_half_life_min": 45,
}


def seed(hill):
    hill.db.executescript(open("schema.sql").read())
    hill.db.execute(
        "INSERT INTO missions VALUES (?,?,?,?,?,?)",
        ("M-007", "multi-failure repo debug (toy)", '["R-auth","R-cache",'
         '"R-queue"]', 100, 20.0, utc_now()),
    )
    for rid, label, tag, pressure, fail in [
        ("R-auth", "auth-subsystem", "auth", 0.9, 0),
        ("R-cache", "cache-layer", "cache", 0.4, 0),
        ("R-queue", "queue-worker", "queue", 0.9, 1),
    ]:
        hill.db.execute(
            "INSERT INTO regions VALUES (?,?,?,?,?,?,?)",
            (rid, "M-007", label, tag, pressure, "open", fail),
        )
    # One hot confirmed trail (attracts W-1 to R-auth, Example A) + one stale
    # single-source trail on R-cache (decays away, HYP-001).
    hill.db.execute(
        "INSERT INTO trails VALUES (?,?,?,?,?,?,?,?,?)",
        ("trail-seed-A", "R-auth", "attract", 0.80,
         json.dumps(["art-seed-1", "art-seed-2", "art-seed-3"]), 0.75, 0.9,
         utc_now(), "local"),
    )
    hill.db.execute(
        "INSERT INTO trails VALUES (?,?,?,?,?,?,?,?,?)",
        ("trail-seed-B", "R-cache", "attract", 0.55, json.dumps(["art-seed-9"]),
         0.33, 0.4, "2026-09-03T00:00:00Z", "local"),
    )
    hill.db.execute(
        "INSERT INTO harness VALUES (?,?)",
        ("hill/v12-dup-0", json.dumps(HARNESS_V12)),
    )
    hill.db.commit()


def make_handlers():
    state = {"R-queue-A-tried": False}

    def auth(approach):
        return True, "auth fix verified"

    def cache(approach):
        return True, "cache fix verified"

    def queue(approach):
        if approach == "approach-A":
            state["R-queue-A-tried"] = True
            return False, "injected failure: approach-A deadlocks"
        return True, "approach-B drains queue cleanly"

    return {"R-auth": auth, "R-cache": cache, "R-queue": queue}


def regions_done(hill):
    rows = hill.db.execute("SELECT id, status FROM regions").fetchall()
    return {r["id"]: r["status"] for r in rows}


def main():
    if os.path.exists(DB):
        os.remove(DB)
    hill = Hill(DB)
    seed(hill)
    H = hill.load_harness()
    handlers = make_handlers()
    w1 = Worker("W-1", {"auth": 0.9, "cache": 0.5, "queue": 0.5})
    w2 = Worker("W-2", {"auth": 0.4, "cache": 0.9, "queue": 0.6})

    max_rounds = 12
    for rnd in range(max_rounds):
        snap = hill.perceive("M-007")  # shared snapshot: races possible
        for w in (w1, w2):
            if all(s == "done" for s in regions_done(hill).values()):
                break
            w.step(hill, "M-007", H, handlers, snapshot=dict(snap))
        if all(s == "done" for s in regions_done(hill).values()):
            print("all regions done after round %d" % (rnd + 1))
            break

    # Dup-0 audit: no region ever held two live claims at once. The claims
    # table is append-only truth: overlapping live windows would show as two
    # claims on one region with neither released before the other acquired.
    dup_violations = 0
    for (rid,) in hill.db.execute("SELECT DISTINCT region_id FROM claims"):
        acc = hill.db.execute(
            "SELECT acquired_at, released_at, lease_until FROM claims "
            "WHERE region_id=? ORDER BY acquired_at", (rid,)).fetchall()
        live_until = None
        for c in acc:
            end = c["released_at"] or c["lease_until"]
            if live_until is not None and c["acquired_at"] < live_until:
                dup_violations += 1
            live_until = end if (live_until is None or end > live_until) \
                else live_until

    artifacts = hill.db.execute("SELECT COUNT(*) c FROM artifacts").fetchone()["c"]
    fails = hill.db.execute(
        "SELECT COUNT(*) c FROM artifacts WHERE test_result='fail'").fetchone()["c"]
    status = regions_done(hill)
    print("regions:", status)
    print("artifacts:", artifacts, "fails:", fails)
    print("W-1 calls/conflicts/idles: %d/%d/%d" %
          (w1.tool_calls, w1.claim_conflicts, w1.idles))
    print("W-2 calls/conflicts/idles: %d/%d/%d" %
          (w2.tool_calls, w2.claim_conflicts, w2.idles))
    print("dup-0 violations:", dup_violations)

    ok = all(s == "done" for s in status.values()) and dup_violations == 0
    w1.persist(hill, "M-007", "success" if ok else "fail")
    w2.persist(hill, "M-007", "success" if ok else "fail")
    print("VERDICT:", "MECHANISM_OK" if ok else "MECHANISM_FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
