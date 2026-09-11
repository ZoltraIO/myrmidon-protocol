import sys
import threading

sys.path.insert(0, ".")

from app.cursor import PageCursor
from app.pipeline import IngestPool
from app.quota import QuotaGuard


def test_quota_allows_valid_after_refill():
    q = QuotaGuard(rate_per_s=10.0, burst=2.0)
    t0 = q.last
    assert q.allow(now=t0) is True
    assert q.allow(now=t0) is True
    assert q.allow(now=t0 + 1.0) is True, "valid request rejected: bucket never refilled"


def test_quota_still_limits_burst():
    q = QuotaGuard(rate_per_s=0.0, burst=1.0)
    t0 = q.last
    assert q.allow(now=t0) is True
    assert q.allow(now=t0 + 1_000_000.0) is False, "burst limit not enforced"


def test_pipeline_no_deadlock_under_retry():
    q = IngestPool(max_attempts=5)
    result = {}

    def run():
        try:
            result["ok"] = q.submit_with_retry("toxic")
        except Exception as e:  # noqa: BLE001
            result["error"] = repr(e)

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(timeout=10)
    assert not t.is_alive(), "DEADLOCK: ingest pool stuck under retry"
    assert result.get("ok") is True, f"retry failed: {result}"


def test_pipeline_delivers_normal_item():
    # Threaded like the retry test: the frozen bug deadlocks in the main thread
    # too, so every pipeline exercise is deadlock-safe.
    q = IngestPool()
    result = {}

    def run():
        try:
            result["ok"] = q.submit_with_retry("normal")
        except Exception as e:  # noqa: BLE001
            result["error"] = repr(e)

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(timeout=5)
    assert not t.is_alive(), "DEADLOCK: ingest pool stuck on a normal item"
    assert result.get("ok") is True, f"delivery failed: {result}"
    assert q.delivered == ["normal"]


def test_cursor_returns_newest_page():
    c = PageCursor(page=2)
    for item in ("a", "b", "c"):
        c.record(item)
    assert c.latest_page() == ["b", "c"], "cursor served the oldest records"


def test_cursor_single_page_whole_window():
    c = PageCursor(page=5)
    c.record("x")
    c.record("y")
    assert c.latest_page() == ["x", "y"]
