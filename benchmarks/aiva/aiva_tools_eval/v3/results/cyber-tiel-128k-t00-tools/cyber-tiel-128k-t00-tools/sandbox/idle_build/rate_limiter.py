"""Token-bucket rate limiter.

A token-bucket rate limiter holds a bucket of tokens (max capacity). Each
request consumes one token. Tokens refill at refill_per_second per second.
If the bucket is empty, the request is rejected. This smooths bursts while
enforcing an average rate.
"""

import time


class RateLimiter:
    """A token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold (max burst).
        refill_per_second: Number of tokens added per second.
    """

    def __init__(self, capacity, refill_per_second):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._bucket = float(capacity)
        self._last = time.monotonic()

    def _refill(self):
        """Add tokens accrued since the last call, capped at capacity."""
        now = time.monotonic()
        elapsed = now - self._last
        self._last = now
        self._bucket = min(self.capacity, self._bucket + elapsed * self.refill_per_second)

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty."""
        self._refill()
        if self._bucket >= 1:
            self._bucket -= 1
            return True
        return False
