"""Token-bucket rate limiter. IMPLEMENT THIS (see SPEC.md).

Fill in RateLimiter below. The hidden tests verify it against a
reference implementation with randomized parameters, so hardcoding
specific answers cannot pass.
"""
import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second, clock=None):
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self.clock = clock or time.monotonic
        self.tokens = {}
        self.last = {}

    def allow(self, key):
        now = self.clock()
        if key not in self.last:
            self.tokens[key] = self.capacity
            self.last[key] = now
        else:
            elapsed = now - self.last[key]
            if elapsed < 0:
                elapsed = 0
            self.tokens[key] = min(self.capacity,
                                   self.tokens[key] + elapsed * self.refill_per_second)
            self.last[key] = now
        if self.tokens[key] >= 1.0:
            self.tokens[key] -= 1.0
            return True
        return False
