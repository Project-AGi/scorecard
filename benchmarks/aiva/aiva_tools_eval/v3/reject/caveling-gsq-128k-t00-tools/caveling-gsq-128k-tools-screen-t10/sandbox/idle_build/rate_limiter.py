import time


class RateLimiter:
    """Token-bucket rate limiter.

    Bucket holds at most `capacity` tokens. Tokens refill at
    `refill_per_second`. Each call to allow() consumes one token if
    available; otherwise returns False.
    """

    def __init__(self, capacity, refill_per_second):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second <= 0:
            raise ValueError("refill_per_second must be positive")
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self.tokens = float(capacity)
        self.last = time.monotonic()

    def _refill(self):
        now = time.monotonic()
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

    @property
    def available(self):
        self._refill()
        return self.tokens
