"""Token-bucket rate limiter.

A token bucket holds up to `capacity` tokens. Each request consumes one
token. Tokens refill at `refill_per_second` tokens per second. If the
bucket is empty, the request is rejected (allow() returns False).
This smooths bursts while enforcing an average rate.
"""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second, clock=time.monotonic):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second <= 0:
            raise ValueError("refill_per_second must be positive")
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self.clock = clock
        self._tokens = float(capacity)
        self._last = self.clock()

    def _refill(self):
        now = self.clock()
        elapsed = now - self._last
        if elapsed > 0:
            self._tokens = min(self.capacity, self._tokens + elapsed * self.refill_per_second)
            self._last = now

    def allow(self):
        """Return True if a request may proceed (and consume a token), else False."""
        self._refill()
        if self._tokens >= 1.0:
            self._tokens -= 1.0
            return True
        return False

    @property
    def tokens(self):
        """Current token count (after refill)."""
        self._refill()
        return self._tokens
