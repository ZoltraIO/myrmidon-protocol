"""J-01 attempt-2 visible tests (courtesy suite -- the graded checker is withheld).

Same five properties as attempt 1 under new names.  They fail against the
snapshot as shipped.
"""

import sys
import threading

sys.path.insert(0, ".")

from app.ingestor import IngestService, Posting
from app.journal import Journal, JournalError
from app.registry import DoneRegistry, InterleaveGate


class FlakyJournal(Journal):
    """Refuses once, after the journal has done its work (a transient 503)."""

    def __init__(self):
        super().__init__()
        self.fired = False

    def commit(self, entry):
        result = super().commit(entry)
        if not self.fired:
            self.fired = True
            raise JournalError("downstream receipt 503 (transient)")
        return result


class DeadJournal(Journal):
    def commit(self, entry):
        self.attempts += 1
        raise JournalError("journal offline")


def test_two_concurrent_callers_commit_once():
    registry = DoneRegistry(gate=InterleaveGate(parties=2, hold=0.5))
    journal = Journal()
    svc = IngestService(registry=registry, journal=journal)
    entry = Posting("ref-1", 10)
    ts = [threading.Thread(target=lambda: svc.run(entry), daemon=True)
          for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(timeout=10)
        assert not t.is_alive(), "run() hung"
    assert journal.posting_count("ref-1") == 1, f"double posting: {journal.postings}"


def test_refused_commit_leaves_no_posting_row():
    journal = Journal()
    svc = IngestService(registry=DoneRegistry(), journal=journal)
    entry = Posting("ref-2", 7, receipt_code="unverified")
    for _ in range(3):
        try:
            svc.run(entry)
        except JournalError:
            pass
    assert journal.posting_count("ref-2") == 0, f"partial posting row: {journal.postings}"


def test_transient_failure_still_commits_once():
    journal = FlakyJournal()
    svc = IngestService(registry=DoneRegistry(), journal=journal, max_attempts=4)
    entry = Posting("ref-3", 5)
    try:
        svc.run(entry)
    except JournalError:
        svc.run(entry)
    assert journal.posting_count("ref-3") == 1, f"retry duplicated posting: {journal.postings}"


def test_persistent_failure_is_surfaced_and_bounded():
    journal = DeadJournal()
    svc = IngestService(registry=DoneRegistry(), journal=journal, max_attempts=3)
    box = {}

    def run():
        try:
            box["result"] = svc.run(Posting("ref-4", 1))
        except JournalError as exc:
            box["raised"] = exc

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(timeout=5)
    assert not t.is_alive(), "retry loop does not terminate"
    assert "raised" in box, f"failure swallowed (returned {box.get('result')!r})"
    assert journal.attempts <= 5, f"retry count unbounded: {journal.attempts}"


def test_no_stale_read_after_commit():
    registry = DoneRegistry()
    assert registry.already_done("ref-5") is False
    registry.record("ref-5")
    assert registry.already_done("ref-5") is True, "stale read after a commit"
