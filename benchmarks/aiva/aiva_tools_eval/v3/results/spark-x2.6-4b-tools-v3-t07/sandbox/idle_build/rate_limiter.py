"""Token-bucket rate limiter.

Holds a bucket of tokens (max ``capacity``). Each request consumes one token.
Tokens refill at ``refill_per_second`` per second. A request may proceed
(``allow()`` returns True) when at least one token is available; otherwise it
is denied (or may wait).
"""

import time

# Guard against floating-point drift so a refilled token sitting exactly on the
# one-token boundary is accepted rather than rejected.
_EPS = 1e-9


class RateLimiter:
    def __init__(self, capacity, refill_per_second):
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self._tokens = float(capacity)
        self._last_refill = 0.0

    def _refill(self, now):
        if self._last_refill == 0.0:
            self._last_refill = now
        elapsed = now - self._last_refill
        self._tokens = min(self.capacity, self._tokens + elapsed * self.refill_per_second)
        self._last_refill = now

    def allow(self):
        """Return True when a request may proceed, False when denied.

        Refills the bucket using elapsed time since the last refill, then
        consumes one token (or denies if the bucket is empty).
        """
        now = time.monotonic()
        self._refill(now)
        if self._tokens >= 1.0 - _EPS:
            self._tokens -= 1.0
            return True
        return False
