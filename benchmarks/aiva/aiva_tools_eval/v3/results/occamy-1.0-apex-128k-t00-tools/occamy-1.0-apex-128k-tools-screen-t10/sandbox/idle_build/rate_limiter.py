"""Token-bucket rate limiter.

A token bucket of capacity N holds up to N tokens. Tokens refill at
refill_per_second rate. Each allowed request consumes one token.
When the bucket is empty, requests are denied.
"""

import time


class RateLimiter:
    """Token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold (N).
        refill_per_second: Number of tokens added per second (R).
    """

    def __init__(self, capacity, refill_per_second):
        if capacity < 0:
            raise ValueError("capacity must be >= 0")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be >= 0")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._bucket = float(capacity)  # start with a full bucket
        self._last = time.monotonic()

    def _refill(self):
        now = time.monotonic()
        elapsed = now - self._last
        if elapsed > 0 and self.refill_per_second > 0:
            added = elapsed * self.refill_per_second
            self._bucket = min(self.capacity, self._bucket + added)
        self._last = now

    def allow(self):
        """Return True if a request may proceed, False when the bucket is empty.

        Consumes one token on success.
        """
        self._refill()
        if self._bucket >= 1.0:
            self._bucket -= 1.0
            return True
        return False

    @property
    def tokens(self):
        """Current number of available tokens (for inspection/testing)."""
        self._refill()
        return self._bucket
