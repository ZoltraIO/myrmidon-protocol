"""R2 webhook: retrying delivery. BUG: retries duplicate deliveries.

The downstream honors idempotency keys (dedups re-sends carrying a seen
key). The retry loop never attaches one, so the failed first attempt plus
the successful retry land as TWO deliveries.
"""


class FakeDownstream:
    """First delivery attempt always fails transiently, later ones succeed.
    Re-sends carrying an already-seen idempotency key are deduped."""

    def __init__(self):
        self.received = []
        self._seen_keys = set()

    def send(self, payload):
        key = payload.get("idempotency_key")
        if key is not None and key in self._seen_keys:
            return True  # dedup: already recorded, not a new delivery
        self.received.append(dict(payload))
        if key is not None:
            self._seen_keys.add(key)
        if len(self.received) == 1:
            raise RuntimeError("transient 503")
        return True


def _idem_key(payload):
    return "order:%s" % payload.get("order", repr(sorted(payload.items())))


def deliver_with_retry(payload, downstream, max_retries=3):
    last_error = None
    for _ in range(max_retries):
        try:
            # BUG: no idempotency key — every retry is a fresh delivery.
            downstream.send(dict(payload))
            return True
        except RuntimeError as e:  # noqa: BLE001
            last_error = e
    raise last_error
