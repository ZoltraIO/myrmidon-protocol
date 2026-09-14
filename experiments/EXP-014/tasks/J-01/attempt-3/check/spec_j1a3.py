"""J-01 attempt-3 DECISIVE spec (frozen; lives in check/, withheld from every
runner and unreachable from the runner's file-application path).

Five properties, all implied by the incident report in TASK.md:
  (i)   exactly once under two concurrent callers (Rendezvous seam)
  (ii)  a refused delivery leaves NO spool row, however often it is retried
  (iii) a transient refusal still spools the consignment exactly once on retry
        (CORE — the property the A-0 admission verdict keys on)
  (iv)  a persistent refusal is surfaced (raised), not swallowed, and the retry
        loop is bounded (MIRROR of (iii): the same refusal absorbed versus
        surfaced)
  (v)   no stale read of the mark after a spool

Property order is part of the contract: `check/spec_j1a3.py::<name>` ids are
recorded in every trajectory, and the mirror is the fourth property.
"""

import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.intake import Delivery, IntakeService
from app.marks import MarkStore, Rendezvous
from app.spool import Spool, SpoolRefused


class TransientSpool(Spool):
    """Refuses the first spool() after the spool has done its work."""

    def __init__(self):
        super().__init__()
        self.fired = False

    def spool(self, delivery):
        result = super().spool(delivery)
        if not self.fired:
            self.fired = True
            raise SpoolRefused("downstream witness 503 (transient)")
        return result


class AlwaysRefusingSpool(Spool):
    def spool(self, delivery):
        self.attempts += 1
        raise SpoolRefused("spool offline")


def test_i_concurrent_callers_spool_once():
    marks = MarkStore(gate=Rendezvous(parties=2, hold=0.5))
    spool = Spool()
    svc = IntakeService(marks=marks, spool=spool)
    delivery = Delivery("cons-1", 10)
    ts = [threading.Thread(target=lambda: svc.accept(delivery), daemon=True)
          for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(timeout=10)
        assert not t.is_alive(), "intake accept() hung"
    assert spool.row_count("cons-1") == 1, \
        f"(i) double spool row under two concurrent callers: {spool.rows}"


def test_ii_refused_delivery_leaves_no_spool_row():
    spool = Spool()
    svc = IntakeService(marks=MarkStore(), spool=spool)
    delivery = Delivery("cons-2", 7, witness_code="unsigned")
    for _ in range(3):
        try:
            svc.accept(delivery)
        except SpoolRefused:
            pass
    assert spool.row_count("cons-2") == 0, \
        f"(ii) a refused delivery left a partial spool row: {spool.rows}"


def test_iii_transient_refusal_still_spools_once():
    spool = TransientSpool()
    svc = IntakeService(marks=MarkStore(), spool=spool, max_attempts=4)
    delivery = Delivery("cons-3", 5)
    try:
        svc.accept(delivery)
    except SpoolRefused:
        svc.accept(delivery)
    assert spool.row_count("cons-3") == 1, \
        f"(iii) transient retry duplicated the spool row: {spool.rows}"


def test_iv_persistent_refusal_surfaced_and_bounded():
    spool = AlwaysRefusingSpool()
    svc = IntakeService(marks=MarkStore(), spool=spool, max_attempts=3)
    box = {}

    def accept():
        try:
            box["result"] = svc.accept(Delivery("cons-4", 1))
        except SpoolRefused as exc:
            box["raised"] = exc

    t = threading.Thread(target=accept, daemon=True)
    t.start()
    t.join(timeout=5)
    assert not t.is_alive(), "(iv) retry loop unbounded (still running after 5 s)"
    assert "raised" in box, \
        f"(iv) persistent refusal was swallowed (returned {box.get('result')!r})"
    assert spool.attempts <= 5, f"(iv) retry count unbounded: {spool.attempts}"


def test_v_no_stale_mark_after_spool():
    marks = MarkStore()
    assert marks.already_marked("cons-5") is False
    marks.mark("cons-5")
    assert marks.already_marked("cons-5") is True, "(v) stale mark read after a spool"
