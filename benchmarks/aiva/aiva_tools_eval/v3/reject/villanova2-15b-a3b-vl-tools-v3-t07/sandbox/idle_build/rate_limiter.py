import time
from typing import Optional

class RateLimiter:
    """
    Token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold.
        refill_per_second: Rate at which tokens are added per second.
    """
    def __init__(self, capacity: int, refill_per_second: float):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._bucket = capacity
        self._last_refill = time.perf_counter()

    def allow(self) -> bool:
        """
        Determine if the request may proceed.
        Returns True if a token is available, False otherwise.
        """
        now = time.perf_counter()
        refill = (now - self._last_refill) * self.refill_per_second
        self._bucket = min(self.capacity, self._bucket + refill)
        self._last_refill = now

        if self._bucket >= 1:
            self._bucket -= 1
            return True
        else:
            return False

    def get_bucket(self) -> float:
        """
        Return the current number of tokens in the bucket.
        """
        return self._bucket

    def reset(self) -> None:
        """Reset the bucket to full capacity."""
        self._bucket = self.capacity