"""Token-bucket rate limiter.

A token bucket holds up to `capacity` tokens. Each request consumes one token.
Tokens refill at `refill_per_second` tokens per second. If the bucket is empty,
the request is denied (returns False). This smooths bursts while enforcing an
average rate.
"""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second, clock=None):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second <= 0:
            raise ValueError("refill_per_second must be positive")
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self.tokens = float(capacity)
        self.last_refill = None
        self._clock = clock if clock is not None else time.monotonic

    def _refill(self, now):
        if self.last_refill is None:
            self.last_refill = now
            return
        elapsed = now - self.last_refill
        if elapsed > 0:
            self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_per_second)
            self.last_refill = now

    def allow(self):
        """Return True if a request may proceed (and consume one token)."""
        now = self._clock()
        self._refill(now)
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False

    def tokens_available(self):
        """Current number of tokens (after refill)."""
        now = self._clock()
        self._refill(now)
        return self.tokens
