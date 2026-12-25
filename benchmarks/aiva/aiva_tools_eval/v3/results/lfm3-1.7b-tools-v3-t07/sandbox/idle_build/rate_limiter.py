import time

class RateLimiter:
    """Token-bucket rate limiter.

    Parameters:
    - capacity: maximum number of tokens in the bucket (N).
    - refill_per_second: tokens added per second (R).
    """

    def __init__(self, capacity: int, refill_per_second: float):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.bucket = capacity
        self.last_refill = time.monotonic()

    def allow(self) -> bool:
        """Return True if a request may proceed (bucket has at least one token),
        otherwise return False when the bucket is empty."""
        now = time.monotonic()
        elapsed = now - self.last_refill
        refill = elapsed * self.refill_per_second
        self.bucket = min(self.capacity, self.bucket + refill)
        self.last_refill = now
        if self.bucket >= 1:
            self.bucket -= 1
            return True
        else:
            return False
