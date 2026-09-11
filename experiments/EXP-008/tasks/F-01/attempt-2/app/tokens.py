"""S1 dispatch: API keys. BUG: accepts expired keys, rejects live ones."""

import time


class ApiKey:
    def __init__(self, owner, valid_until):
        self.owner = owner
        self.valid_until = valid_until


def issue_key(owner, ttl_s=7200):
    return ApiKey(owner, time.time() + ttl_s)


def valid_key(key):
    if key is None:
        return False
    now = time.time()
    # BUG: polarity flipped — live keys read as expired, expired as live.
    if key.valid_until > now:
        return False
    return True
