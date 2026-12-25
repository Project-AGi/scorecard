"""Token-bucket rate limiter implementation."""
import time


class RateLimiter:
    """A token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold.
        refill_per_second: Rate at which tokens are added (tokens per second).
    """

    def __init__(self, capacity: int, refill_per_second: float):
        if capacity <= 0:
            raise ValueError("Capacity must be positive")
        if refill_per_second <= 0:
            raise ValueError("Refill rate must be positive")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        # Start with a full bucket
        self.tokens = float(capacity)
        self.last_refill_time = time.monotonic()

    def _refill(self) -> None:
        """Refill tokens based on elapsed time."""
        now = time.monotonic()
        elapsed = now - self.last_refill_time
        tokens_to_add = elapsed * self.refill_per_second
        self.tokens = min(self.capacity, self.tokens + tokens_to_add)
        self.last_refill_time = now

    def allow(self) -> bool:
        """Check if a request may proceed.

        Returns:
            True if a token is available and consumed; False otherwise.
        """
        self._refill()
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False
