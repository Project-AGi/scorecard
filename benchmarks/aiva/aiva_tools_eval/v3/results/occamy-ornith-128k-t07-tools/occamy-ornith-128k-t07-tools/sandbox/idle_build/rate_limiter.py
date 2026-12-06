"""Token-bucket rate limiter.

A token bucket holds up to `capacity` tokens. Tokens refill at
`refill_per_second` per second (fractional tokens accumulate). Each
allowed request consumes one token; if fewer than one token is
available the request is denied.
"""

import time


class RateLimiter:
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
        now = time.monotonic()
        elapsed = now - self._last
        if elapsed > 0 and self.refill_per_second > 0:
            self._bucket = min(
                float(self.capacity), self._bucket + elapsed * self.refill_per_second
            )
        self._last = now

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty."""
        self._refill()
        if self._bucket >= 1.0:
            self._bucket -= 1.0
            return True
        return False
