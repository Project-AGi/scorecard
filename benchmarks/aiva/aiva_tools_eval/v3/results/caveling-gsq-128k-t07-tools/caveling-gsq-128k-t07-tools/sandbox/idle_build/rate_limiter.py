import time


class RateLimiter:
    """Token-bucket rate limiter.

    Bucket holds up to `capacity` tokens. Tokens refill at `refill_per_second`.
    Each allowed request consumes one token.
    """

    def __init__(self, capacity, refill_per_second, clock=time.monotonic):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second <= 0:
            raise ValueError("refill_per_second must be positive")
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self.tokens = float(capacity)
        self.last = clock()
        self.clock = clock

    def _refill(self):
        now = self.clock()
        elapsed = now - self.last
        if elapsed > 0:
            self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_per_second)
            self.last = now

    def allow(self):
        self._refill()
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False
