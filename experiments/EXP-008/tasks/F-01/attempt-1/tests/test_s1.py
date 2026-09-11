import sys
import threading

sys.path.insert(0, ".")

from app.broker import DispatchQueue
from app.store import SnapshotCache
from app.tokens import check_token, mint


def test_tokens_accept_valid():
    tok = mint("dispatch", ttl_s=3600)
    assert check_token(tok) is True, "valid token rejected"


def test_tokens_reject_expired():
    tok = mint("dispatch", ttl_s=-10)
    assert check_token(tok) is False, "expired token accepted"


def test_broker_no_deadlock_under_retry():
    q = DispatchQueue(max_retries=5)
    result = {}

    def run():
        try:
            result["ok"] = q.dispatch_with_retry("poison")
        except Exception as e:  # noqa: BLE001
            result["error"] = repr(e)

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(timeout=10)
    assert not t.is_alive(), "DEADLOCK: broker stuck under retry"
    assert result.get("ok") is True, f"retry failed: {result}"


def test_store_serves_fresh():
    c = SnapshotCache(ttl_s=60)
    c.set("k", "v", now=1000.0)
    assert c.get("k", now=1010.0) == "v"


def test_store_expires_stale():
    c = SnapshotCache(ttl_s=60)
    c.set("k", "v", now=1000.0)
    assert c.get("k", now=1200.0) is None, "stale read served"
