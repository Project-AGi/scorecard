"""Token-bucket rate limiter.

The bucket holds up to `capacity` tokens. Each `allow()` call consumes one
token. Tokens refill continuously at `refill_per_second`, capped at capacity.
If the bucket is empty, the request is denied.
"""

import time


class RateLimiter:
    def __init__(self, capacity: int, refill_per_second: float, _clock=time.monotonic):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        if refill_per_second <= 0:
            raise ValueError("refill_per_second must be > 0")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._clock = _clock
        self.tokens = float(capacity)
        self.last = _clock()

    def _refill(self) -> None:
        now = self._clock()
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
    rl = RateLimiter(capacity=3, refill_per_second=1)
    print([rl.allow() for _ in range(5)])