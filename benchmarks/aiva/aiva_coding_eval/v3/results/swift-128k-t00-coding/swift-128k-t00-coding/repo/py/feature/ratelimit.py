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
        self._buckets = {}  # key -> (tokens, last_time)

    def allow(self, key):
        now = self.clock()
        if key not in self._buckets:
            self._buckets[key] = (float(self.capacity), now)
            tokens, last_time = self._buckets[key]
        else:
            tokens, last_time = self._buckets[key]
            # Refill
            elapsed = now - last_time
            if elapsed > 0:
                tokens = min(self.capacity, tokens + elapsed * self.refill_per_second)
            self._buckets[key] = (tokens, now)

        if tokens >= 1.0:
            self._buckets[key] = (tokens - 1.0, now)
            return True
        return False
