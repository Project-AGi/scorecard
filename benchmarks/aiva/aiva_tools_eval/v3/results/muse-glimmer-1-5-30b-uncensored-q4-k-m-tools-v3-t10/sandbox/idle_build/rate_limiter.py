"""Token-bucket rate limiter.

A token bucket holds up to ``capacity`` tokens. Each allowed request
consumes one token. Tokens refill continuously at ``refill_per_second``
tokens per second, up to the capacity. When the bucket holds at least
one token a request may proceed; otherwise it is denied.

Refill is computed lazily on each request from the elapsed time since
the previous request (using ``time.monotonic``), so no background
thread or timer is needed and the bucket never exceeds its capacity.
"""

import time


class RateLimiter:
    """A token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold
            (the maximum burst size). Must be positive.
        refill_per_second: Rate at which tokens refill, in tokens
            per second. Must be non-negative.
    """

    def __init__(self, capacity, refill_per_second):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be non-negative")

        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        # Start with a full bucket so an initial burst up to capacity
        # is allowed, as in the pseudocode (bucket = N).
        self._tokens = float(capacity)
        self._last_refill = time.monotonic()

    def _refill(self):
        """Add tokens earned since the last refill, capped at capacity."""
        now = time.monotonic()
        elapsed = now - self._last_refill
        if elapsed > 0:
            self._tokens = min(
                self.capacity,
                self._tokens + elapsed * self.refill_per_second,
            )
            self._last_refill = now

    def allow(self):
        """Return True if a request may proceed, False if bucket is empty.

        Consumes one token when allowed. A request is allowed when the
        (refilled) bucket holds at least one token.
        """
        self._refill()
        if self._tokens >= 1:
            self._tokens -= 1
            return True
        return False
