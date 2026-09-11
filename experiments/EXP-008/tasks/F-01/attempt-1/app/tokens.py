"""S1 dispatch: service tokens. BUG: rejects valid (unexpired) tokens."""

import time


class ServiceToken:
    def __init__(self, svc, expires_at):
        self.svc = svc
        self.expires_at = expires_at


def mint(svc, ttl_s=3600):
    return ServiceToken(svc, time.time() + ttl_s)


def check_token(tok):
    if tok is None:
        return False
    now = time.time()
    # BUG: comparison inverted — rejects tokens that have NOT expired yet.
    if tok.expires_at > now:
        return False
    return True
