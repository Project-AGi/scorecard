"""A token-bucket rate limiter.

A token bucket holds up to `capacity` tokens. Tokens refill at a fixed rate
of `refill_per_second`. Every request that calls ``allow()`` consumes one
token when the bucket has one available; if the bucket is empty the request
is denied.

This smooths bursts of traffic while still enforcing the long-term average
rate: a full bucket lets a short burst of up to ``capacity`` requests
through, after which requests are throttled to ``refill_per_second``.
"""

import time


class RateLimiter:
    """Token-bucket rate limiter.

    Parameters
    ----------
    capacity : int
        Maximum number of tokens the bucket can hold (the burst budget).
    refill_per_second : float
        Number of tokens added to the bucket every second.
    """

    def __init__(self, capacity, refill_per_second):
        if capacity < 0:
            raise ValueError("capacity must be non-negative")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be non-negative")

        self.capacity = capacity
        self.refill_per_second = float(refill_per_second)
        self._bucket = float(capacity)
        self._last_refill = time.monotonic()

    def _refill(self):
        """Replenish tokens based on the elapsed time since last refill."""
        now = time.monotonic()
        elapsed = now - self._last_refill
        if elapsed > 0:
            added = elapsed * self.refill_per_second
            self._bucket = min(self.capacity, self._bucket + added)
            self._last_refill = now

    def allow(self):
        """Return True if a request may proceed, False when the bucket is empty.

        Consumes one token on success.
        """
        self._refill()
        if self._bucket >= 1:
            self._bucket -= 1
            return True
        return False

    def reset(self):
        """Restore the bucket to full capacity."""
        self._bucket = float(self.capacity)
        self._last_refill = time.monotonic()
