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

    def allow(self, key):
        now = self.clock()
        bucket = self._buckets.get(key)
        if bucket is None:
            # New key starts full at first use.
            bucket = [float(self.capacity), now]
            self._buckets[key] = bucket
        tokens, last = bucket
        # Continuous refill, capped at capacity.
        tokens = min(self.capacity, tokens + (now - last) * self.refill_per_second)
        bucket[1] = now
        if tokens >= 1:
            bucket[0] = tokens - 1
            return True
        bucket[0] = tokens
        return False
