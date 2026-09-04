import sys
import threading

sys.path.insert(0, ".")

from app.auth import issue, validate_token
from app.cache import TTLCache
from app.queue import RetryWorker


def test_auth_accepts_valid_token():
    tok = issue("ada", ttl_s=3600)
    assert validate_token(tok) is True, "valid token rejected"


def test_auth_rejects_expired_token():
    tok = issue("ada", ttl_s=-10)
    assert validate_token(tok) is False, "expired token accepted"


def test_queue_no_deadlock_under_retry():
    w = RetryWorker(max_retries=5)
    result = {}

    def run():
        try:
            result["ok"] = w.process_with_retry("boom")
        except Exception as e:  # noqa: BLE001
            result["error"] = repr(e)

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(timeout=10)
    assert not t.is_alive(), "DEADLOCK: worker stuck under retry"
    assert result.get("ok") is True, f"retry failed: {result}"


def test_cache_serves_fresh():
    c = TTLCache(ttl_s=60)
    c.set("k", "v", now=1000.0)
    assert c.get("k", now=1010.0) == "v"


def test_cache_expires_stale():
    c = TTLCache(ttl_s=60)
    c.set("k", "v", now=1000.0)
    assert c.get("k", now=1200.0) is None, "stale read served"
