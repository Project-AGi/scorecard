"""Token-bucket rate limiter.

A token bucket holds up to `capacity` tokens. Each request consumes one
token. Tokens refill continuously at `refill_per_second` tokens per second,
up to the capacity. A request is allowed when at least one token is
available; otherwise it is denied (the bucket is empty).

This smooths bursts while enforcing an average rate of `refill_per_second`
requests per second, with bursts of up to `capacity` requests.
"""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second, clock=time.monotonic):
        """
        capacity: maximum number of tokens the bucket can hold (burst size).
        refill_per_second: rate at which tokens are added back to the bucket.
        clock: injectable time source (defaults to time.monotonic), for tests.
        """
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second <= 0:
            raise ValueError("refill_per_second must be positive")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._clock = clock
        self._tokens = float(capacity)  # start full
        self._last = clock()

    def _refill(self):
        now = self._clock()
        elapsed = now - self._last
        if elapsed > 0:
            self._tokens = min(
                self.capacity, self._tokens + elapsed * self.refill_per_second
            )
            self._last = now

    def allow(self):
        """Return True if the request may proceed, False if the bucket is empty."""
        self._refill()
        if self._tokens >= 1:
            self._tokens -= 1
            return True
        return False

    @property
    def tokens(self):
        """Current token count (after refill). Useful for introspection/tests."""
        self._refill()
        return self._tokens