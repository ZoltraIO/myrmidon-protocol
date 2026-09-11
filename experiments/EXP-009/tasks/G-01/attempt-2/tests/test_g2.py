import sys
import threading

sys.path.insert(0, ".")

from app.credit import CreditWindow
from app.stager import StageRunner
from app.watermark import OffsetWatermark


def test_credit_replenishes_valid_tenant():
    w = CreditWindow(per_s=12.0, burst=3.0)
    t0 = w.last_refill
    assert w.spend(now=t0) is True
    assert w.spend(now=t0) is True
    assert w.spend(now=t0) is True
    assert w.spend(now=t0 + 1.0) is True, "valid tenant refused: window never replenished"


def test_credit_enforces_burst():
    w = CreditWindow(per_s=0.0, burst=1.0)
    t0 = w.last_refill
    assert w.spend(now=t0) is True
    assert w.spend(now=t0 + 1_000_000.0) is False, "burst cap not enforced"


def test_stager_no_deadlock_under_retry():
    s = StageRunner(retries=7)
    result = {}

    def run():
        try:
            result["ok"] = s.run_with_retry("poison-pill")
        except Exception as e:  # noqa: BLE001
            result["error"] = repr(e)

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(timeout=10)
    assert not t.is_alive(), "DEADLOCK: stage runner stuck under retry"
    assert result.get("ok") is True, f"retry failed: {result}"


def test_stager_stages_normal_item():
    # Threaded like the retry test: the frozen bug deadlocks in the main thread
    # too, so every stager exercise is deadlock-safe.
    s = StageRunner()
    result = {}

    def run():
        try:
            result["ok"] = s.run_with_retry("normal")
        except Exception as e:  # noqa: BLE001
            result["error"] = repr(e)

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(timeout=5)
    assert not t.is_alive(), "DEADLOCK: stage runner stuck on a normal item"
    assert result.get("ok") is True, f"delivery failed: {result}"
    assert s.staged == ["normal"]


def test_watermark_includes_newest_marks():
    w = OffsetWatermark(span=2)
    for mark in (1, 2, 3, 4):
        w.advance(mark)
    assert w.window() == [3, 4], "watermark dropped the newest marks"


def test_watermark_span_larger_than_history():
    w = OffsetWatermark(span=9)
    w.advance(1)
    w.advance(2)
    assert w.window() == [1, 2]
