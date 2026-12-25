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
        # Per-key (token_count, last_refill_time); new keys start full.
        self._buckets = {}

    def allow(self, key):
        now = self.clock()
        tokens, last = self._buckets.get(key, (self.capacity, now))
        if key not in self._buckets:
            tokens = self.capacity
        else:
            elapsed = max(0.0, now - last)
            if elapsed > 0 and self.refill_per_second > 0:
                tokens = min(self.capacity,
                             tokens + elapsed * self.refill_per_second)
        if tokens >= 1:
            tokens -= 1
            self._buckets[key] = (tokens, now)
            return True
        self._buckets[key] = (tokens, now)
        return False