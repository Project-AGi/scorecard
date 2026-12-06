"""Token-bucket rate limiter (see SPEC.md)."""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second, clock=None):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.clock = clock if clock is not None else time.monotonic
        # key -> (tokens, last_refill_time)
        self._buckets = {}

    def allow(self, key):
        now = self.clock()
        bucket = self._buckets.get(key)
        if bucket is None:
            # A new key starts full at first use.
            tokens = float(self.capacity)
        else:
            tokens, last = bucket
            tokens = min(
                self.capacity,
                tokens + (now - last) * self.refill_per_second,
            )
        if tokens >= 1:
            self._buckets[key] = (tokens - 1, now)
            return True
        self._buckets[key] = (tokens, now)
        return False
