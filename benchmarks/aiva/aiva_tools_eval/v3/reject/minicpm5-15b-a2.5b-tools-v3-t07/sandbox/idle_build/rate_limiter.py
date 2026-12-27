"""Token-bucket rate limiter.

A bucket holds up to `capacity` tokens. Each call to allow() consumes one
token. Tokens refill at `refill_per_second` tokens per second. A request is
accepted while there is at least one token to consume. This smooths bursts while
enforcing an average rate of refill_per_second requests per second.
"""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second <= 0:
            raise ValueError("refill_per_second must be positive")
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self.tokens = self.capacity
        self.last = time.monotonic()

    def _refill(self):
        elapsed = time.monotonic() - self.last
        if elapsed <= 0:
            return
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_per_second)
        self.last = time.monotonic()

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty."""
        self._refill()
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False

    def tokens_available(self):
        self._refill()
        return self.tokens
