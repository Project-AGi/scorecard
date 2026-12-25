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
        if key not in self._buckets:
            # New key starts full (capacity tokens) at first use.
            self._buckets[key] = [float(self.capacity), now]
        tokens, last = self._buckets[key]
        # Refill continuously, capped at capacity.
        tokens = min(self.capacity, tokens + self.refill_per_second * (now - last))
        if tokens >= 1:
            tokens -= 1
            self._buckets[key] = [tokens, now]
            return True
        self._buckets[key] = [tokens, now]
        return False
