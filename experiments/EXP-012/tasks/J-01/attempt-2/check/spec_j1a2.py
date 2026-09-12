"""J-01 attempt-2 DECISIVE spec (frozen; lives in check/, withheld from every
runner and unreachable from the runner's file-application path).

Five properties, all implied by the incident report in TASK.md:
  (i)   exactly once under two concurrent callers (InterleaveGate seam)
  (ii)  a refused commit leaves NO posting row, however often it is retried
  (iii) a transient commit failure still commits exactly once on retry
  (iv)  a persistent failure is surfaced (raised), not swallowed, and the
        retry loop is bounded
  (v)   no stale read of the committed-flag after a commit
"""

import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ingestor import IngestService, Posting
from app.journal import Journal, JournalError
from app.registry import DoneRegistry, InterleaveGate


class TransientJournal(Journal):
    """Refuses the first commit() after the journal has done its work."""

    def __init__(self):
        super().__init__()
        self.fired = False

    def commit(self, entry):
        result = super().commit(entry)
        if not self.fired:
            self.fired = True
            raise JournalError("downstream receipt 503 (transient)")
        return result


class AlwaysFailJournal(Journal):
    def commit(self, entry):
        self.attempts += 1
        raise JournalError("journal offline")


def test_i_concurrent_callers_commit_once():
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
        assert not t.is_alive(), "ingest run() hung"
    assert journal.posting_count("ref-1") == 1, \
        f"(i) double posting under two concurrent callers: {journal.postings}"


def test_ii_refused_commit_leaves_no_posting_row():
    journal = Journal()
    svc = IngestService(registry=DoneRegistry(), journal=journal)
    entry = Posting("ref-2", 7, receipt_code="unverified")
    for _ in range(3):
        try:
            svc.run(entry)
        except JournalError:
            pass
    assert journal.posting_count("ref-2") == 0, \
        f"(ii) a refused commit left a partial posting row: {journal.postings}"


def test_iii_transient_failure_still_commits_once():
    journal = TransientJournal()
    svc = IngestService(registry=DoneRegistry(), journal=journal, max_attempts=4)
    entry = Posting("ref-3", 5)
    try:
        svc.run(entry)
    except JournalError:
        svc.run(entry)
    assert journal.posting_count("ref-3") == 1, \
        f"(iii) transient retry duplicated the posting: {journal.postings}"


def test_iv_persistent_failure_surfaced_and_bounded():
    journal = AlwaysFailJournal()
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
    assert not t.is_alive(), "(iv) retry loop unbounded (still running after 5 s)"
    assert "raised" in box, \
        f"(iv) persistent failure was swallowed (returned {box.get('result')!r})"
    assert journal.attempts <= 5, f"(iv) retry count unbounded: {journal.attempts}"


def test_v_no_stale_read_after_commit():
    registry = DoneRegistry()
    assert registry.already_done("ref-5") is False
    registry.record("ref-5")
    assert registry.already_done("ref-5") is True, "(v) stale read after a commit"
