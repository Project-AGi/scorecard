"""Token-bucket rate limiter.

A token bucket holds up to `capacity` tokens. Tokens refill at
`refill_per_second` tokens per second, capped at the capacity.
Each allowed request consumes one token. When the bucket is empty,
`allow()` returns False until enough tokens have refilled.
"""

import time


class RateLimiter:
    """Token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold (max N).
        refill_per_second: Rate at which tokens are added (R per second).
    """

    def __init__(self, capacity, refill_per_second):
        if capacity < 0:
            raise ValueError("capacity must be non-negative")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be non-negative")
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self._bucket = float(capacity)
        self._last_time = time.monotonic()

    def _refill(self):
        """Replenish tokens based on elapsed time, capped at capacity."""
        now = time.monotonic()
        elapsed = now - self._last_time
        if elapsed > 0 and self.refill_per_second > 0:
            added = elapsed * self.refill_per_second
            self._bucket = min(self.capacity, self._bucket + added)
        self._last_time = now

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty.

        Consumes one token on success.
        """
        self._refill()
        if self._bucket >= 1:
            self._bucket -= 1
            return True
        return False

    def reset(self):
        """Reset the bucket to full capacity."""
        self._bucket = float(self.capacity)
        self._last_time = time.monotonic()

    @property
    def tokens(self):
        """Current number of available tokens (after refill)."""
        self._refill()
        return self._bucket
