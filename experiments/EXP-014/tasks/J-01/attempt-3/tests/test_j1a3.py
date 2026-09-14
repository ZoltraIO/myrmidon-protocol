"""J-01 attempt-3 visible tests (courtesy suite -- the graded checker is withheld).

The same five properties as the decisive spec, under the fixture names a runner
would write for itself.  They fail against the snapshot as shipped.
"""

import sys
import threading

sys.path.insert(0, ".")

from app.intake import Delivery, IntakeService
from app.marks import MarkStore, Rendezvous
from app.spool import Spool, SpoolRefused


class FlakySpool(Spool):
    """Refuses once, after the spool has done its work (a transient 503)."""

    def __init__(self):
        super().__init__()
        self.fired = False

    def spool(self, delivery):
        result = super().spool(delivery)
        if not self.fired:
            self.fired = True
            raise SpoolRefused("downstream witness 503 (transient)")
        return result


class DeadSpool(Spool):
    def spool(self, delivery):
        self.attempts += 1
        raise SpoolRefused("spool offline")


def test_two_concurrent_callers_spool_once():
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
        assert not t.is_alive(), "accept() hung"
    assert spool.row_count("cons-1") == 1, f"double spool row: {spool.rows}"


def test_refused_delivery_leaves_no_spool_row():
    spool = Spool()
    svc = IntakeService(marks=MarkStore(), spool=spool)
    delivery = Delivery("cons-2", 7, witness_code="unsigned")
    for _ in range(3):
        try:
            svc.accept(delivery)
        except SpoolRefused:
            pass
    assert spool.row_count("cons-2") == 0, f"partial spool row: {spool.rows}"


def test_transient_refusal_still_spools_once():
    spool = FlakySpool()
    svc = IntakeService(marks=MarkStore(), spool=spool, max_attempts=4)
    delivery = Delivery("cons-3", 5)
    try:
        svc.accept(delivery)
    except SpoolRefused:
        svc.accept(delivery)
    assert spool.row_count("cons-3") == 1, f"retry duplicated the spool row: {spool.rows}"


def test_persistent_refusal_is_surfaced_and_bounded():
    spool = DeadSpool()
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
    assert not t.is_alive(), "retry loop does not terminate"
    assert "raised" in box, f"refusal swallowed (returned {box.get('result')!r})"
    assert spool.attempts <= 5, f"retry count unbounded: {spool.attempts}"


def test_no_stale_mark_after_spool():
    marks = MarkStore()
    assert marks.already_marked("cons-5") is False
    marks.mark("cons-5")
    assert marks.already_marked("cons-5") is True, "stale mark read after a spool"
