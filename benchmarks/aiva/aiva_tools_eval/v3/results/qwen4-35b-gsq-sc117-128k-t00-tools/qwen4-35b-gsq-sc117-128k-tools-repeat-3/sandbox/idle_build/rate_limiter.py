"""Token-bucket rate limiter.

A token bucket holds at most `capacity` tokens. Tokens refill continuously at
`refill_per_second`. Each request consumes one token; if the bucket is empty
the request is denied. This smooths bursts while enforcing an average rate.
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
        self._tokens = float(capacity)
        self._last = _clock()
        self._clock = _clock

    def _refill(self) -> None:
        now = self._clock()
        elapsed = now - self._last
        if elapsed > 0:
            self._tokens = min(self.capacity, self._tokens + elapsed * self.refill_per_second)
            self._last = now

    def allow(self) -> bool:
        """Return True if a request may proceed, False if the bucket is empty."""
        self._refill()
        if self._tokens >= 1:
            self._tokens -= 1
            return True
        return False

    def tokens(self) -> float:
        """Current token count (after refill)."""
        self._refill()
        return self._tokens


if __name__ == "__main__":
    limiter = RateLimiter(capacity=3, refill_per_second=1)
    print([limiter.allow() for _ in range(5)])  # 3 allowed, then denied
    time.sleep(1.1)
    print(limiter.allow())  # refilled -> allowed
