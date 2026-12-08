"""Token-bucket rate limiter.

A token-bucket rate limiter holds a bucket of tokens (max `capacity`).
Each request takes one token. Tokens refill at `refill_per_second`.
If the bucket is empty, the request is rejected (returns False).
This smooths bursts while enforcing an average rate.
"""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second <= 0:
            raise ValueError("refill_per_second must be positive")
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self.tokens = float(capacity)
        self.last_refill = None

    def _refill(self, now):
        if self.last_refill is None:
            self.last_refill = now
            return
        elapsed = now - self.last_refill
        if elapsed > 0:
            self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_per_second)
            self.last_refill = now

    def allow(self, now=None):
        """Return True if a request may proceed (and consume one token)."""
        if now is None:
            now = time.monotonic()
        self._refill(now)
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False

    def tokens_available(self, now=None):
        """Current number of tokens (after refill), without consuming."""
        if now is None:
            now = time.monotonic()
        self._refill(now)
        return self.tokens
