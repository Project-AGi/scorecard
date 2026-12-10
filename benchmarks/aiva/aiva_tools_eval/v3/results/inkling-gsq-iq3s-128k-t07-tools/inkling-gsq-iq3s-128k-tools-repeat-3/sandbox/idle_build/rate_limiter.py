"""Token-bucket rate limiter.

A token bucket holds up to `capacity` tokens. Each request consumes one token.
Tokens refill at `refill_per_second` tokens per second, up to the capacity.
If the bucket is empty, the request is denied (returns False).

This smooths bursts while enforcing an average rate: a burst of up to
`capacity` requests is allowed instantly, then requests are throttled to
the refill rate.
"""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second, clock=None):
        """
        capacity: maximum number of tokens the bucket can hold (> 0).
        refill_per_second: tokens added per second (>= 0).
        clock: optional callable returning current time (seconds). Defaults
               to time.monotonic. Injectable for testing.
        """
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be non-negative")
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self.tokens = float(capacity)
        self._clock = clock if clock is not None else time.monotonic
        self.last = self._clock()

    def _refill(self):
        now = self._clock()
        elapsed = now - self.last
        if elapsed > 0:
            self.tokens = min(
                self.capacity, self.tokens + elapsed * self.refill_per_second
            )
            self.last = now

    def allow(self):
        """Return True if a request may proceed (consumes one token), else False."""
        self._refill()
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False

    def tokens_available(self):
        """Current number of tokens (after refill). Useful for introspection/tests."""
        self._refill()
        return self.tokens

    def time_until_next_token(self):
        """Seconds until one more token is available (0 if one is available now)."""
        self._refill()
        if self.tokens >= 1.0:
            return 0.0
        if self.refill_per_second <= 0:
            return float("inf")
        return (1.0 - self.tokens) / self.refill_per_second
