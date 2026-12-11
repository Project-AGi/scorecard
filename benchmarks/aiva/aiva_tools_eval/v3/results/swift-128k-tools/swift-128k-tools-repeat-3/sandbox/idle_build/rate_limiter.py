"""Token-bucket rate limiter.

A token-bucket rate limiter holds a bucket of tokens (max `capacity`).
Each request consumes one token. Tokens refill at `refill_per_second`
per second, up to the capacity. If the bucket is empty, the request is
denied. This smooths bursts while enforcing an average rate.
"""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.bucket = float(capacity)
        self.last = time.monotonic()

    def _refill(self):
        now = time.monotonic()
        elapsed = now - self.last
        self.bucket = min(self.capacity, self.bucket + elapsed * self.refill_per_second)
        self.last = now

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty."""
        self._refill()
        if self.bucket >= 1:
            self.bucket -= 1
            return True
        return False
