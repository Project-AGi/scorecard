"""A token-bucket rate limiter.

A token bucket holds up to `capacity` tokens. Tokens refill at a steady
rate of `refill_per_second` per second. Every request that passes through
`allow()` consumes exactly one token; if no token is available the request
is rejected (False) instead of proceeding.

This smooths bursts of traffic: a full bucket can absorb a short burst of
up to `capacity` requests, while the sustained rate can never exceed
`refill_per_second`.
"""

import time


class RateLimiter:
    """Token-bucket rate limiter.

    Parameters
    ----------
    capacity : int
        Maximum number of tokens the bucket can hold (max N).
    refill_per_second : float
        Number of tokens added to the bucket each second (R).
    """

    def __init__(self, capacity, refill_per_second):
        if capacity < 0:
            raise ValueError("capacity must be non-negative")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be non-negative")

        self.capacity = capacity
        self.refill_per_second = float(refill_per_second)
        self._bucket = float(capacity)  # start with a full bucket
        self._last_time = time.monotonic()

    def _refill(self):
        """Replenish tokens based on elapsed time since the last request."""
        now = time.monotonic()
        elapsed = now - self._last_time
        if elapsed > 0 and self.refill_per_second > 0:
            added = elapsed * self.refill_per_second
            self._bucket = min(self.capacity, self._bucket + added)
        self._last_time = now

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty.

        Each allowed request consumes one token. Refills are computed
        lazily from the real elapsed time before every decision.
        """
        self._refill()
        if self._bucket >= 1:
            self._bucket -= 1
            return True
        return False
