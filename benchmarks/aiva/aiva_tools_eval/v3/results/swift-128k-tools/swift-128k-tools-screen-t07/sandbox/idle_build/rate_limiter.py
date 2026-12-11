"""Token-bucket rate limiter.

A token-bucket rate limiter holds a bucket of tokens (max = capacity).
Each request consumes one token. Tokens refill continuously at
``refill_per_second`` per second. If the bucket is empty when a request
arrives, the request is denied (returns False). This smooths bursts while
enforcing an average rate.
"""

import time


class RateLimiter:
    def __init__(self, capacity: float, refill_per_second: float):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be non-negative")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._bucket = float(capacity)
        self._last = time.monotonic()

    def allow(self) -> bool:
        """Try to consume one token. Return True if the request may proceed,
        False if the bucket is empty."""
        now = time.monotonic()
        elapsed = now - self._last
        self._bucket = min(
            self.capacity, self._bucket + elapsed * self.refill_per_second
        )
        self._last = now
        if self._bucket >= 1:
            self._bucket -= 1
            return True
        return False
