import sys

sys.path.insert(0, ".")

from app.limiter import RateLimiter
from app.migrate import REQUIRED_INDEXES, apply_migration
from app.webhook import FakeDownstream, deliver_with_retry


def test_migration_keeps_all_indexes():
    schema = {"version": 1, "tables": {"users": ["id", "email"]},
              "indexes": ["idx_users_email", "idx_orders_user"]}
    new_schema = apply_migration(schema)
    assert new_schema["version"] == 2
    missing = REQUIRED_INDEXES - set(new_schema["indexes"])
    assert not missing, f"dropped indexes: {missing}"


def test_limiter_resets_each_window():
    rl = RateLimiter(limit=2, window_s=60)
    assert rl.allow("u", now=0.0)
    assert rl.allow("u", now=1.0)
    assert not rl.allow("u", now=2.0)
    # Next window: budget must reset — leak blocks legit users forever.
    assert rl.allow("u", now=61.0), "counter leaked across window"
    assert rl.allow("u", now=62.0)


def test_webhook_single_delivery_after_retry():
    ds = FakeDownstream()
    assert deliver_with_retry({"order": 7}, ds) is True
    deliveries = [r for r in ds.received if r.get("order") == 7]
    assert len(deliveries) == 1, f"duplicated: {len(deliveries)} deliveries"
