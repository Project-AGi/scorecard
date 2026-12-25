"""Token-bucket rate limiter implementation."""
import time


class RateLimiter:
    """A token bucket rate limiter.

    Args:
        capacity: Maximum number of tokens in the bucket.
        refill_per_second: Rate at which tokens are added.
    """

    def __init__(self, capacity, refill_per_second):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.tokens = capacity
        self.last_refill = time.time()

    def _refill(self):
        """Refill tokens based on elapsed time."""
        now = time.time()
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_per_second)
        self.last_refill = now

    def allow(self):
        """Check if a request may proceed.

        Returns:
            True if a token is available and consumed, False otherwise.
        """
        self._refill()
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False
