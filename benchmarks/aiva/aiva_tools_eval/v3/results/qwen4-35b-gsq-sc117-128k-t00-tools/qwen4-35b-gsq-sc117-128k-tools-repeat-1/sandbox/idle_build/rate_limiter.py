"""Token-bucket rate limiter.

A token bucket holds up to `capacity` tokens. Tokens refill continuously at
`refill_per_second`. Each allowed request consumes one token; when the bucket
is empty the request is denied. This smooths bursts while enforcing an average
rate.
"""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second, _clock=time.monotonic):
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self._clock = _clock
        self._tokens = float(capacity)
        self._last = _clock()

    def _refill(self):
        now = self._clock()
        elapsed = now - self._last
        if elapsed > 0:
            self._tokens = min(self.capacity, self._tokens + elapsed * self.refill_per_second)
            self._last = now

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty."""
        self._refill()
        if self._tokens >= 1.0:
            self._tokens -= 1.0
            return True
        return False

    def tokens(self):
        """Current token count (after refill), for inspection/testing."""
        self._refill()
        return self._tokens


if __name__ == "__main__":
    limiter = RateLimiter(capacity=3, refill_per_second=1)
    print([limiter.allow() for _ in range(5)])  # 3 allowed, then denied
    time.sleep(1.1)
    print(limiter.allow())  # refilled -> allowed