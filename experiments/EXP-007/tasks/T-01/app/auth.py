"""R1 auth: token validation. BUG: rejects valid (unexpired) tokens."""

import time


class Token:
    def __init__(self, user, expires_at):
        self.user = user
        self.expires_at = expires_at


def issue(user, ttl_s=3600):
    return Token(user, time.time() + ttl_s)


def validate_token(tok):
    if tok is None:
        return False
    now = time.time()
    # BUG: comparison inverted — rejects tokens that have NOT expired yet.
    if tok.expires_at > now:
        return False
    return True
