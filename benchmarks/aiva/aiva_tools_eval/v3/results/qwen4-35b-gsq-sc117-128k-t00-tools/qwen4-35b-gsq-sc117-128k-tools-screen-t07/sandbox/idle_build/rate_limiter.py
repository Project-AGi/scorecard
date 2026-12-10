"""Token-bucket rate limiter.

The bucket holds up to `capacity` tokens. Tokens refill continuously at
`refill_per_second` tokens per second. Each call to `allow()` consumes one
token if available (returns True), otherwise returns False.

This smooths bursts while enforcing a steady average rate: a caller may
burst up to `capacity` requests immediately, but sustained throughput
is capped at `refill_per_second`.
"""

import time


class RateLimiter:
    def __init__(self, capacity: int, refill_per_second: float,
                 _clock=time.monotonic):
        """
        capacity: maximum number of tokens the bucket can hold (burst size).
        refill_per_second: tokens added back per second (sustained rate).
        _clock: injectable time source for testing.
        """
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second <= 0:
            raise ValueError("refill_per_second must be positive")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._tokens = float(capacity)  # start full
        self._last = _clock()
        self._clock = _clock

    def _refill(self):
        now = self._clock()
        elapsed = now - self._last
        if elapsed > 0:
            self._tokens = min(self.capacity,
                               self._tokens + elapsed * self.refill_per_second)
            self._last = now

    def allow(self) -> bool:
        """Return True if a request may proceed, False if the bucket is empty."""
        self._refill()
        if self._tokens >= 1.0:
            self._tokens -= 1.0
            return True
        return False

    @property
    def tokens(self) -> float:
        """Current token count (after refill), for introspection/tests."""
        self._refill()
        return self._tokens