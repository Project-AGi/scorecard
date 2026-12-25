"""Token-bucket rate limiter.

A token-bucket rate limiter holds a bucket of tokens (max `capacity`). Each
request consumes one token. Tokens refill at `refill_per_second` per second.
If the bucket is empty, the request is denied. This smooths bursts while
enforcing an average rate.

Reference implementation (from notes/rate_limiting_pseudocode.txt):
    bucket = N; last = now.
    On request: refill = (now - last) * R; bucket = min(N, bucket + refill); last = now.
    If bucket >= 1: bucket -= 1, allow. Else: deny.
"""

import time


class RateLimiter:
    """A token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket may hold (burst size).
        refill_per_second: Number of tokens added to the bucket per second.
    """

    def __init__(self, capacity, refill_per_second):
        if capacity < 0:
            raise ValueError("capacity must be non-negative")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be non-negative")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._bucket = float(capacity)
        self._last = time.monotonic()

    def _refill(self):
        """Add tokens accrued since the last call, capped at capacity."""
        now = time.monotonic()
        elapsed = now - self._last
        if elapsed > 0:
            self._bucket = min(self.capacity, self._bucket + elapsed * self.refill_per_second)
        self._last = now

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty."""
        self._refill()
        if self._bucket >= 1:
            self._bucket -= 1
            return True
        return False

    @property
    def tokens(self):
        """Return the current (refilled) token count as a float."""
        self._refill()
        return self._bucket
