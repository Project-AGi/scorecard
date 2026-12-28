"""Token-bucket rate limiter.

A bucket holds at most `capacity` tokens. Each request consumes one token.
Tokens refill continuously at `refill_per_second` tokens per second, capped at
`capacity`. If the bucket has at least one token, the request is allowed;
otherwise it is rejected.
"""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be non-negative")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._tokens = float(capacity)  # start full
        self._last = time.monotonic()

    def _refill(self):
        now = time.monotonic()
        elapsed = now - self._last
        self._tokens = min(self.capacity, self._tokens + elapsed * self.refill_per_second)
        self._last = now

    def allow(self):
        """Return True if the request may proceed, False if the bucket is empty."""
        self._refill()
        if self._tokens >= 1.0:
            self._tokens -= 1.0
            return True
        return False

    @property
    def tokens(self):
        self._refill()
        return self._tokens
