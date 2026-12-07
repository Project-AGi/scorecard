"""Token-bucket rate limiter. IMPLEMENT THIS (see SPEC.md)."""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second, clock=None):
        if capacity < 0:
            raise ValueError("capacity must be >= 0")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be >= 0")
        self.capacity = int(capacity)
        self.refill_per_second = float(refill_per_second)
        self.clock = clock if clock is not None else time.monotonic
        self._buckets = {}

    def allow(self, key):
        if self.capacity == 0:
            return False
        now = self.clock()
        if key not in self._buckets:
            # A new key starts full (capacity tokens) at first use.
            tokens = float(self.capacity)
            self._buckets[key] = (tokens, now)
        tokens, last_time = self._buckets[key]
        if self.refill_per_second > 0:
            elapsed = now - last_time
            if elapsed > 0:
                tokens = min(float(self.capacity),
                             tokens + elapsed * self.refill_per_second)
        if tokens >= 1.0:
            self._buckets[key] = (tokens - 1.0, now)
            return True
        self._buckets[key] = (tokens, now)
        return False
