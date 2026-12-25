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
        self.clock = clock or time.monotonic
        self.buckets = {}  # key -> [tokens, last_refill]

    def allow(self, key):
        now = self.clock()
        if key in self.buckets:
            tokens, last = self.buckets[key]
        else:
            # A new key starts full (capacity tokens) at first use.
            tokens = float(self.capacity)
            last = now
        # Refill continuously, capped at capacity.
        tokens = min(self.capacity, tokens + (now - last) * self.refill_per_second)
        self.buckets[key] = [tokens, now]
        if tokens >= 1:
            self.buckets[key][0] = tokens - 1
            return True
        return False
