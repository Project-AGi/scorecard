"""Token-bucket rate limiter. IMPLEMENT THIS (see SPEC.md).

Fill in RateLimiter below. The hidden tests verify it against a
reference implementation with randomized parameters, so hardcoding
specific answers cannot pass.
"""
import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second, clock=None):
        if capacity < 0:
            raise ValueError("capacity must be >= 0")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be >= 0")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.clock = clock if clock is not None else time.monotonic
        self._buckets = {}

    def _bucket(self, key):
        now = self.clock()
        if key not in self._buckets:
            self._buckets[key] = [now, float(self.capacity)]
            return
        last, tokens = self._buckets[key]
        elapsed = now - last
        if elapsed > 0 and self.refill_per_second > 0:
            tokens = min(float(self.capacity), tokens + elapsed * self.refill_per_second)
            self._buckets[key][0] = now
            self._buckets[key][1] = tokens

    def allow(self, key):
        self._bucket(key)
        last, tokens = self._buckets[key]
        if self.capacity == 0 or tokens < 1:
            return False
        self._buckets[key][1] = tokens - 1
        return True
