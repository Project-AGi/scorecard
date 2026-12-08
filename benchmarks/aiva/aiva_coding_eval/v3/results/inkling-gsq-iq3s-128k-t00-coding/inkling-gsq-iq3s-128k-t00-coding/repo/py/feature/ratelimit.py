"""Token-bucket rate limiter. IMPLEMENT THIS (see SPEC.md).

Fill in RateLimiter below. The hidden tests verify it against a
reference implementation with randomized parameters, so hardcoding
specific answers cannot pass.
"""
import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second, clock=None):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.clock = clock if clock is not None else time.monotonic
        self._buckets = {}  # key -> [tokens, last_time]

    def _tokens(self, key):
        now = self.clock()
        b = self._buckets.get(key)
        if b is None:
            b = [float(self.capacity), now]
            self._buckets[key] = b
            return b
        elapsed = now - b[1]
        if elapsed > 0:
            b[0] = min(self.capacity, b[0] + elapsed * self.refill_per_second)
            b[1] = now
        return b

    def allow(self, key):
        if self.capacity == 0:
            return False
        b = self._tokens(key)
        if b[0] >= 1.0:
            b[0] -= 1.0
            return True
        return False
