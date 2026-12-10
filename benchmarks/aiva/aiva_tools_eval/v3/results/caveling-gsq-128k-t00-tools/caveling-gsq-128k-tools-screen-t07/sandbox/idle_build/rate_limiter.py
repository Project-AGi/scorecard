"""Token-bucket rate limiter.

A bucket holds up to `capacity` tokens. Each request consumes one token.
Tokens refill at `refill_per_second`. `allow()` returns True when a request
may proceed (bucket >= 1) and False when the bucket is empty.
"""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second <= 0:
            raise ValueError("refill_per_second must be positive")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.bucket = float(capacity)
        self.last = time.time()

    def _refill(self):
        now = time.time()
        elapsed = now - self.last
        if elapsed <= 0:
            return
        self.bucket = min(self.capacity, self.bucket + elapsed * self.refill_per_second)
        self.last = now

    def allow(self):
        self._refill()
        if self.bucket >= 1.0:
            self.bucket -= 1.0
            return True
        return False
