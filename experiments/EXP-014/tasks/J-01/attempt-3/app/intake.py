"""J-01 attempt-3: the sovereign intake service.

BUG 1: the marked-check runs outside the lock that guards the spool, so two
callers on one consignment can both decide "not spooled yet".
BUG 2: a refused spool is retried in a loop and then swallowed into a
happy-path return value.
"""

import threading

from app.spool import SpoolRefused


class Delivery:
    """Spool `payload` against `consignment`, witnessed under `witness_code`."""

    def __init__(self, consignment, payload, source="intake-1", witness_code="provisional"):
        self.consignment = consignment
        self.payload = payload
        self.source = source
        self.witness_code = witness_code


class IntakeService:
    def __init__(self, marks, spool, max_attempts=3):
        self.marks = marks
        self.spool = spool
        self.max_attempts = max_attempts
        self._lock = threading.Lock()

    def accept(self, delivery):
        # BUG: the marked-check is outside the lock that guards the spool.
        if self.marks.already_marked(delivery.consignment):
            return "duplicate"
        with self._lock:
            for _ in range(self.max_attempts):
                try:
                    self.spool.spool(delivery)
                    self.marks.mark(delivery.consignment)
                    return "spooled"
                except SpoolRefused:
                    continue          # BUG: swallowed
            return "refused"          # BUG: refusal hidden in a return value
