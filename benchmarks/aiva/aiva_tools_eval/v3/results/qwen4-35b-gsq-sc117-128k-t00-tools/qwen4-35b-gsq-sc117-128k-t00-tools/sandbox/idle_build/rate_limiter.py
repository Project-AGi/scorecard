"""Token-bucket rate limiter.

A token bucket holds up to `capacity` tokens. Requests consume one token each.
Tokens refill continuously at `refill_per_second` tokens per second, capped at
`capacity`. When the bucket has a token the request is allowed; otherwise it is
rejected (the bucket is empty). This smooths bursts while enforcing an average
rate of `refill_per_second` requests per second.
"""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be non-negative")
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self._tokens = float(capacity)
        self._last = time.monotonic()

    def _refill(self):
        now = time.monotonic()
        elapsed = now - self._last
        self._last = now
        self._tokens = min(self.capacity, self._tokens + elapsed * self.refill_per_second)

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty."""
        self._refill()
        if self._tokens >= 1:
            self._tokens -= 1
            return True
        return False

    @property
    def tokens(self):
        self._refill()
        return self._tokens
