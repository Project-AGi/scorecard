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
        self._tokens = {}
        self._last = {}

    def _bucket(self, key, now):
        if key not in self._tokens:
            self._tokens[key] = float(self.capacity)
            self._last[key] = now
        return self._tokens[key], self._last[key]

    def allow(self, key):
        now = self.clock()
        tokens, last = self._bucket(key, now)
        if self.refill_per_second > 0:
            tokens = min(self.capacity, tokens + (now - last) * self.refill_per_second)
        self._tokens[key] = tokens
        self._last[key] = now
        if tokens >= 1.0:
            self._tokens[key] = tokens - 1.0
            return True
        return False
