"""Token-bucket rate limiter.

A token bucket holds at most `capacity` tokens. Tokens refill continuously at
`refill_per_second`. Each request consumes one token; if the bucket is empty
the request is denied. This smooths bursts while enforcing an average rate.
"""

import time


class RateLimiter:
    def __init__(self, capacity: float, refill_per_second: float):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second <= 0:
            raise ValueError("refill_per_second must be positive")
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self.tokens = float(capacity)  # start full
        self.last = time.monotonic()

    def _refill(self) -> None:
        now = time.monotonic()
        elapsed = now - self.last
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_per_second)
        self.last = now

    def allow(self) -> bool:
        """Return True if a request may proceed, False if the bucket is empty."""
        self._refill()
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False


if __name__ == "__main__":
    limiter = RateLimiter(capacity=3, refill_per_second=1)
    print([limiter.allow() for _ in range(5)])