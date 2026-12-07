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
        self._buckets = {}

    def _get_or_create(self, key):
        if key not in self._buckets:
            self._buckets[key] = {
                "tokens": float(self.capacity),
                "last": self.clock(),
            }
        return self._buckets[key]

    def _refill(self, bucket):
        now = self.clock()
        elapsed = now - bucket["last"]
        if elapsed > 0 and self.refill_per_second > 0:
            bucket["tokens"] = min(
                self.capacity, bucket["tokens"] + elapsed * self.refill_per_second)
            bucket["last"] = now
        return bucket

    def allow(self, key):
        if self.capacity == 0 or self.refill_per_second == 0:
            bucket = self._refill(self._get_or_create(key))
            if bucket["tokens"] >= 1.0:
                bucket["tokens"] -= 1.0
                return True
            return False
        bucket = self._refill(self._get_or_create(key))
        if bucket["tokens"] >= 1.0:
            bucket["tokens"] -= 1.0
            return True
        return False
