"""Token-bucket rate limiter.

Model (per notes/rate_limiting.txt & notes/rate_limiting_pseudocode.txt):
  - A bucket holds up to `capacity` tokens.
  - Each request consumes one token; if the bucket is empty the request is
    denied (False).
  - Tokens refill at `refill_per_second` per second continuously between
    consecutive checks.

This smooths bursts while enforcing an average rate.
"""

import time


class RateLimiter:
    """Token-bucket rate limiter.

    Parameters
    ----------
    capacity : int
        Maximum number of tokens the bucket can hold (hard limit).
    refill_per_second : float
        Tokens added to the bucket each second.
    """

    def __init__(self, capacity: int, refill_per_second: float):
        if capacity <= 0:
            raise ValueError("capacity must be a positive integer")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must not be negative")
        self.capacity = int(capacity)
        self.refill_per_second = float(refill_per_second)

        # Internal state
        self._bucket = 0.0        # available tokens
        self._last_refill = time.monotonic()

    def allow(self) -> bool:
        """Return True if the request may proceed (a token is available), else False.

        Refill between the previous check and now, then consume one token if
        the bucket is non-empty.
        """
        now = time.monotonic()
        elapsed = now - self._last_refill
        self._bucket = min(self.capacity, self._bucket + elapsed * self.refill_per_second)
        self._last_refill = now

        if self._bucket >= 1:
            self._bucket -= 1
            return True
        return False

    # Convenience introspection helpers (useful for tests / debugging)
    def current_tokens(self) -> float:
        """Current number of tokens in the bucket."""
        return self._bucket

    def refill_rate_per_second(self) -> float:
        """The configured refill rate."""
        return self.refill_per_second

    def capacity(self) -> int:
        """The bucket capacity."""
        return self.capacity
