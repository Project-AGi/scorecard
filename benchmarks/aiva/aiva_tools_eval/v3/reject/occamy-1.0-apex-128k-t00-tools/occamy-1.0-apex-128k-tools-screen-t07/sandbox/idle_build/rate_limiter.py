"""Token-bucket rate limiter.

A token-bucket rate limiter holds a bucket of tokens up to a maximum
capacity. Each request consumes one token. Tokens refill at a fixed rate
(refill_per_second) over time. If the bucket is empty, a request is
rejected (False); otherwise it is allowed (True).

This smooths short bursts of traffic while enforcing the long-run average
rate of refill_per_second requests per second.
"""

import time


class RateLimiter:
    """Token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold (max N).
        refill_per_second: Number of tokens added per second (rate R).
    """

    def __init__(self, capacity, refill_per_second):
        if capacity < 0:
            raise ValueError("capacity must be non-negative")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be non-negative")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._bucket = float(capacity)
        self._last_refill = time.monotonic()

    def _refill(self):
        """Replenish tokens based on elapsed time since last check."""
        now = time.monotonic()
        elapsed = now - self._last_refill
        if elapsed > 0 and self.refill_per_second > 0:
            added = elapsed * self.refill_per_second
            self._bucket = min(self.capacity, self._bucket + added)
        self._last_refill = now

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty.

        Each allowed request consumes one token. Refills tokens based on
        the time elapsed since the last call.
        """
        self._refill()
        if self._bucket >= 1.0:
            self._bucket -= 1.0
            return True
        return False
