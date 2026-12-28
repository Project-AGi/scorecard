"""A token-bucket rate limiter.

The bucket starts full. Each allowed request consumes one token; tokens are
added continuously at ``refill_per_second`` and never exceed ``capacity``.
"""

import time


class RateLimiter:
    """Limit requests to a continuous average refill rate with burst capacity."""

    def __init__(self, capacity, refill_per_second):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        if refill_per_second < 0:
            raise ValueError("refill_per_second cannot be negative")

        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self._tokens = self.capacity
        self._last_refill = time.monotonic()

    def allow(self):
        """Return True and consume a token if a request may proceed."""
        now = time.monotonic()
        elapsed = now - self._last_refill
        if elapsed > 0:
            self._tokens = min(
                self.capacity,
                self._tokens + elapsed * self.refill_per_second,
            )
            self._last_refill = now

        if self._tokens >= 1.0:
            self._tokens -= 1.0
            return True
        return False
