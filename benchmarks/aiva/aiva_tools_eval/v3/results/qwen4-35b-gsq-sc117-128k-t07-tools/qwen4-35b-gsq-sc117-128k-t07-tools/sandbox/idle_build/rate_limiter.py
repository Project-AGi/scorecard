"""Token-bucket rate limiter.

A token bucket holds at most `capacity` tokens. Tokens refill at
`refill_per_second`. Each `allow()` call consumes one token if available;
otherwise it returns False. This smooths bursts while enforcing an average
rate.
"""

import time


class RateLimiter:
    def __init__(self, capacity: float, refill_per_second: float, _clock=time.monotonic):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second <= 0:
            raise ValueError("refill_per_second must be positive")
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self._tokens = float(capacity)  # start full
        self._last = _clock()
        self._clock = _clock

    def _refill(self):
        now = self._clock()
        elapsed = now - self._last
        self._last = now
        self._tokens = min(self.capacity, self._tokens + elapsed * self.refill_per_second)

    def allow(self) -> bool:
        """Return True if a request may proceed, False if the bucket is empty."""
        self._refill()
        if self._tokens >= 1.0:
            self._tokens -= 1.0
            return True
        return False

    @property
    def tokens(self) -> float:
        """Current token count (after refill)."""
        self._refill()
        return self._tokens