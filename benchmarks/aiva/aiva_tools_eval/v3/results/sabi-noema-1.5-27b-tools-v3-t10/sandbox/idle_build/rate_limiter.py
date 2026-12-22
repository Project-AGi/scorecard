"""Token-bucket rate limiter.

Concept (from notes/rate_limiting*.txt):
- A bucket of at most `capacity` tokens.
- Each allowed request consumes exactly one token.
- Tokens refill continuously at `refill_per_second`.
- If fewer than one token is available, the request is denied.
This smooths bursts while enforcing the average rate.
"""

import time


class RateLimiter:
    """A token-bucket rate limiter.

    Args:
        capacity: maximum number of tokens the bucket can hold.
        refill_per_second: number of tokens added per second (rate R).
    """

    def __init__(self, capacity: float, refill_per_second: float, *, clock=time.monotonic):
        if capacity < 0:
            raise ValueError("capacity must be non-negative")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be non-negative")
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self._clock = clock
        self._tokens = self.capacity
        self._last = self._clock()

    def _refill(self) -> None:
        """Refill the bucket according to the elapsed time, capped at capacity."""
        now = self._clock()
        elapsed = max(0.0, now - self._last)
        self._tokens = min(self.capacity, self._tokens + elapsed * self.refill_per_second)
        self._last = now

    def allow(self) -> bool:
        """Return True if the request may proceed (consuming a token).

        Returns False when the bucket is empty (fewer than 1 token).
        """
        self._refill()
        if self._tokens >= 1.0:
            self._tokens -= 1.0
            return True
        return False

    def pending(self) -> float:
        """Number of tokens currently available (informational)."""
        self._refill()
        return self._tokens
