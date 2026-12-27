import time


class RateLimiter:
    """Token-bucket rate limiter.

    Args:
        capacity: maximum number of tokens in the bucket.
        refill_per_second: how many tokens are added each second.

    The allow() method returns True if a request may proceed (bucket has
    at least one token), False otherwise. The bucket is not refilled on
    deny; it only refills based on elapsed wall-clock time.
    """

    def __init__(self, capacity: int, refill_per_second: float):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second <= 0:
            raise ValueError("refill_per_second must be positive")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.tokens = float(capacity)
        self.last_refill = time.monotonic()

    def _refill(self) -> None:
        now = time.monotonic()
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_per_second)
        self.last_refill = now

    def allow(self) -> bool:
        self._refill()
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False
