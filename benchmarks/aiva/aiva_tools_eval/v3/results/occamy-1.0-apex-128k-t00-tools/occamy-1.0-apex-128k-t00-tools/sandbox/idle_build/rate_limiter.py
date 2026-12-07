"""Token-bucket rate limiter.

A token bucket holds up to `capacity` tokens. Tokens refill at
`refill_per_second` tokens per second. Each allowed request consumes
one token. When the bucket is empty the request is denied.
"""

import time


class RateLimiter:
    """Token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold (N).
        refill_per_second: Rate at which tokens are added (R).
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
        """Replenish tokens based on elapsed time since last call."""
        now = time.monotonic()
        elapsed = now - self._last
        if elapsed > 0 and self.refill_per_second > 0:
            added = elapsed * self.refill_per_second
            self._bucket = min(self.capacity, self._bucket + added)
        self._last = now

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty.

        Each allowed request consumes one token.
        """
        self._refill()
        if self._bucket >= 1.0:
            self._bucket -= 1.0
            return True
        return False
