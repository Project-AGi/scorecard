"""Token-bucket rate limiter implementation."""
import time


class RateLimiter:
    """A token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold.
        refill_per_second: Rate at which tokens are added to the bucket.
    """

    def __init__(self, capacity: float, refill_per_second: float):
        if capacity <= 0 or refill_per_second <= 0:
            raise ValueError("capacity and refill_per_second must be positive")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.tokens = capacity
        self.last_refill = time.time()

    def _refill(self) -> None:
        """Refill tokens based on elapsed time."""
        now = time.time()
        elapsed = now - self.last_refill
        tokens_to_add = elapsed * self.refill_per_second
        self.tokens = min(self.capacity, self.tokens + tokens_to_add)
        self.last_refill = now

    def allow(self) -> bool:
        """Check if a request may proceed.

        Returns:
            True if a token is available and the request is allowed.
            False if the bucket is empty and the request is denied.
        """
        self._refill()
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False
