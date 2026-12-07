"""A token-bucket rate limiter.

A token bucket holds at most `capacity` tokens. Each request consumes one
token. Tokens refill continuously at `refill_per_second` tokens per second,
capped at the capacity. When the bucket has no tokens, requests are denied.
This smooths bursts while enforcing the long-run average rate.
"""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be non-negative")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._tokens = float(capacity)
        self._last = time.monotonic()

    def _refill(self):
        now = time.monotonic()
        elapsed = now - self._last
        self._last = now
        if elapsed > 0 and self.refill_per_second > 0:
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
        return self._tokens
