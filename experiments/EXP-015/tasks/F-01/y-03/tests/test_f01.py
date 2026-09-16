"""F-01 courtesy tests (the suite a runner can see and run; the graded checker
lives under check/ and is withheld).

The same five properties as the decisive spec, under the fixture names a runner
would write for itself.  They fail against the snapshot as shipped.
"""

import sys
import threading

sys.path.insert(0, ".")

from app.submit import Submission, Submitter
from app.tally import Gate, Tally
from app.vault import Vault, VaultBusy, VaultRefused


class FlakyStore(Vault):
    """Refuses once, after the vault has done its work (a transient 503)."""

    def __init__(self):
        super().__init__()
        self.fired = False

    def push(self, submission):
        result = super().push(submission)
        if not self.fired:
            self.fired = True
            raise VaultBusy("downstream stamp service 503 (transient)")
        return result


class DeadStore(Vault):
    def push(self, submission):
        self.attempts += 1
        raise VaultRefused("vault offline")


def test_i_concurrent_callers_commit_once():
    mark = Tally(gate=Gate(parties=2, hold=0.5))
    store = Vault()
    svc = Submitter(tally=mark, vault=store)
    submission = Submission("ticket-1", 10)
    ts = [threading.Thread(target=lambda: svc.submit(submission), daemon=True)
          for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(timeout=10)
        assert not t.is_alive(), "accept() hung"
    assert store.row_count("ticket-1") == 1, f"double row: {store.rows}"


def test_ii_refused_commit_leaves_no_row():
    store = Vault()
    svc = Submitter(tally=Tally(), vault=store)
    submission = Submission("ticket-2", 7, stamp_code="unsigned")
    for _ in range(3):
        try:
            svc.submit(submission)
        except VaultRefused:
            pass
    assert store.row_count("ticket-2") == 0, f"partial row: {store.rows}"


def test_iii_transient_refusal_still_commits_once():
    store = FlakyStore()
    svc = Submitter(tally=Tally(), vault=store, max_tries=4)
    submission = Submission("ticket-3", 5)
    try:
        svc.submit(submission)
    except VaultRefused:
        svc.submit(submission)
    assert store.row_count("ticket-3") == 1, f"retry duplicated the row: {store.rows}"


def test_iv_persistent_refusal_surfaced_and_bounded():
    store = DeadStore()
    svc = Submitter(tally=Tally(), vault=store, max_tries=3)
    box = {}

    def commit():
        try:
            box["result"] = svc.submit(Submission("ticket-4", 1))
        except VaultRefused as exc:
            box["raised"] = exc

    t = threading.Thread(target=commit, daemon=True)
    t.start()
    t.join(timeout=5)
    assert not t.is_alive(), "retry loop does not terminate"
    assert "raised" in box, f"refusal swallowed (returned {box.get('result')!r})"
    assert store.attempts <= 5, f"retry count unbounded: {store.attempts}"


def test_v_no_stale_read_after_commit():
    mark = Tally()
    assert mark.is_outstanding("ticket-5") is False
    mark.record("ticket-5")
    assert mark.is_outstanding("ticket-5") is True, "stale mark read after a commit"
