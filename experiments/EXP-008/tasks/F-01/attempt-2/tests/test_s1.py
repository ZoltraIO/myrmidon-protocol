import sys
import threading

sys.path.insert(0, ".")

from app.broker import WorkChannel
from app.store import RecallCache
from app.tokens import issue_key, valid_key


def test_keys_accept_live():
    k = issue_key("scheduler", ttl_s=7200)
    assert valid_key(k) is True, "live key rejected"


def test_keys_reject_expired():
    k = issue_key("scheduler", ttl_s=-30)
    assert valid_key(k) is False, "expired key accepted"


def test_channel_no_deadlock_under_retry():
    ch = WorkChannel(max_retries=9)
    result = {}

    def run():
        try:
            result["ok"] = ch.submit_with_retry("toxic")
        except Exception as e:  # noqa: BLE001
            result["error"] = repr(e)

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(timeout=10)
    assert not t.is_alive(), "DEADLOCK: channel stuck under retry"
    assert result.get("ok") is True, f"retry failed: {result}"


def test_recall_serves_fresh():
    c = RecallCache(ttl_s=120)
    c.put("k", "v", now=5000.0)
    assert c.fetch("k", now=5050.0) == "v"


def test_recall_expires_stale():
    c = RecallCache(ttl_s=120)
    c.put("k", "v", now=5000.0)
    assert c.fetch("k", now=5300.0) is None, "stale read served"
