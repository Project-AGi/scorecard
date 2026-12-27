"""Token-bucket rate limiter.

The bucket holds up to ``capacity`` tokens and starts full. Each
``allow()`` call first refills the bucket by the time elapsed since the
last call multiplied by ``refill_per_second`` (capped at ``capacity``).
If at least one token is available, one token is consumed and the
request is allowed; otherwise the request is denied.
"""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second, time_func=None):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be non-negative")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._tokens = float(capacity)  # bucket starts full
        self._time_func = time_func or time.monotonic
        self._last = self._time_func()

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty."""
        now = self._time_func()
        elapsed = now - self._last
        if elapsed > 0:
            refill = elapsed * self.refill_per_second
            self._tokens = min(float(self.capacity), self._tokens + refill)
            self._last = now
        if self._tokens >= 1:
            self._tokens -= 1
            return True
        return False
