"""Token-bucket rate limiter.

A token bucket holds up to `capacity` tokens. Tokens refill at
`refill_per_second` tokens per second. Each allowed request consumes
one token; when the bucket is empty, requests are denied (or could
wait). This smooths bursts while still enforcing the long-run average
rate.
"""

import time


class RateLimiter:
    """Token-bucket rate limiter.

    Parameters
    ----------
    capacity : int
        Maximum number of tokens the bucket can hold (max N).
    refill_per_second : float
        Rate at which tokens are added back to the bucket (R per second).
    """

    def __init__(self, capacity, refill_per_second):
        if capacity < 0:
            raise ValueError("capacity must be non-negative")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be non-negative")
        self.capacity = int(capacity)
        self.refill_per_second = float(refill_per_second)
        self._bucket = float(self.capacity)  # start full
        self._last = time.monotonic()

    def _refill(self):
        """Replenish tokens based on elapsed time since last access."""
        now = time.monotonic()
        elapsed = now - self._last
        if elapsed > 0 and self.refill_per_second > 0:
            added = elapsed * self.refill_per_second
            self._bucket = min(self.capacity, self._bucket + added)
        self._last = now

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty.

        Consumes one token on success.
        """
        self._refill()
        if self._bucket >= 1:
            self._bucket -= 1
            return True
        return False

    @property
    def tokens(self):
        """Current available tokens (after refill), for inspection/testing."""
        self._refill()
        return self._bucket
