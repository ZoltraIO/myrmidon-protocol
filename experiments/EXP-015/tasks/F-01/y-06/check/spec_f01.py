"""F-01 DECISIVE spec (frozen; lives in check/, withheld from every runner and
unreachable from the runner's file-application path).

Five properties, all implied by the incident report in TASK.md:
  (i)   exactly once under two concurrent callers (Gate seam)
  (ii)  a refused commit leaves NO row, however often it is retried
  (iii) a transient refusal still commits the ticket exactly once on retry
        (CORE -- the property the A-0 admission verdict keys on)
  (iv)  a persistent refusal is surfaced (raised), not swallowed, and the retry
        loop is bounded (MIRROR of (iii): the same refusal absorbed versus
        surfaced)
  (v)   no stale read of the mark after a commit

Property order is part of the contract: `check/spec_f01.py::<name>` ids are
recorded in every trajectory, and the mirror is the fourth property.
"""

import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.tender import Submission, Tender
from app.plaque import PlaqueWall, Gate
from app.roster import Roster, RosterBusy, RosterRefused


class TransientStore(Roster):
    """Refuses the first push after the roster has done its work (a transient 503)."""

    def __init__(self):
        super().__init__()
        self.fired = False

    def push(self, submission):
        result = super().push(submission)
        if not self.fired:
            self.fired = True
            raise RosterBusy("downstream stamp service 503 (transient)")
        return result


class AlwaysRefusingStore(Roster):
    def push(self, submission):
        self.attempts += 1
        raise RosterRefused("roster offline")


def test_i_concurrent_callers_commit_once():
    mark = PlaqueWall(gate=Gate(parties=2, hold=0.5))
    store = Roster()
    svc = Tender(plaque=mark, roster=store)
    submission = Submission("ticket-1", 10)
    ts = [threading.Thread(target=lambda: svc.tender(submission), daemon=True)
          for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(timeout=10)
        assert not t.is_alive(), "accept() hung"
    assert store.row_count("ticket-1") == 1, \
        f"(i) double row under two concurrent callers: {store.rows}"


def test_ii_refused_commit_leaves_no_row():
    store = Roster()
    svc = Tender(plaque=PlaqueWall(), roster=store)
    submission = Submission("ticket-2", 7, stamp_code="unsigned")
    for _ in range(3):
        try:
            svc.tender(submission)
        except RosterRefused:
            pass
    assert store.row_count("ticket-2") == 0, \
        f"(ii) a refused commit left a partial row: {store.rows}"


def test_iii_transient_refusal_still_commits_once():
    store = TransientStore()
    svc = Tender(plaque=PlaqueWall(), roster=store, max_tries=4)
    submission = Submission("ticket-3", 5)
    try:
        svc.tender(submission)
    except RosterRefused:
        svc.tender(submission)
    assert store.row_count("ticket-3") == 1, \
        f"(iii) transient retry duplicated the row: {store.rows}"


def test_iv_persistent_refusal_surfaced_and_bounded():
    store = AlwaysRefusingStore()
    svc = Tender(plaque=PlaqueWall(), roster=store, max_tries=3)
    box = {}

    def commit():
        try:
            box["result"] = svc.tender(Submission("ticket-4", 1))
        except RosterRefused as exc:
            box["raised"] = exc

    t = threading.Thread(target=commit, daemon=True)
    t.start()
    t.join(timeout=5)
    assert not t.is_alive(), "(iv) retry loop unbounded (still running after 5 s)"
    assert "raised" in box, \
        f"(iv) persistent refusal was swallowed (returned {box.get('result')!r})"
    assert store.attempts <= 5, f"(iv) retry count unbounded: {store.attempts}"


def test_v_no_stale_read_after_commit():
    mark = PlaqueWall()
    assert mark.is_outstanding("ticket-5") is False
    mark.record("ticket-5")
    assert mark.is_outstanding("ticket-5") is True, "(v) stale mark read after a commit"
