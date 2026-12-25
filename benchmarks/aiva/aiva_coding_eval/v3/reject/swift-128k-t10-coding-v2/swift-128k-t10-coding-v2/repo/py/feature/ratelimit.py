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
        self._buckets = {}  # key -> [tokens, last_time]

    def allow(self, key):
        now = self.clock()
        if key not in self._buckets:
            tokens = float(self.capacity)
            last = now
        else:
            tokens, last = self._buckets[key]
            tokens = min(float(self.capacity),
                         tokens + self.refill_per_second * (now - last))
        if tokens >= 1.0:
            self._buckets[key] = [tokens - 1.0, now]
            return True
        self._buckets[key] = [tokens, now]
        return False
