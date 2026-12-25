"""Token Bucket Rate Limiter Implementation.

A token bucket holds a maximum number of tokens (capacity). Requests consume one token.
Tokens refill at a constant rate per second. If no tokens are available, the request is denied.
"""
import time


class RateLimiter:
    """Token bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold.
        refill_per_second: Rate at which tokens are added to the bucket.
    """

    def __init__(self, capacity: int, refill_per_second: float):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.tokens = capacity
        self.last_refill = time.time()

    def allow(self) -> bool:
        """Check if a request may proceed without limitation.

        Refills tokens based on elapsed time and checks if at least one token is
        available.

        Returns:
            True if the request may proceed; False if token bucket is empty.
        """
        now = time.time()
        elapsed = now - self.last_refill
        refill_amount = elapsed * self.refill_per_second
        self.tokens = min(self.capacity, self.tokens + refill_amount)
        self.last_refill = now

        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False
