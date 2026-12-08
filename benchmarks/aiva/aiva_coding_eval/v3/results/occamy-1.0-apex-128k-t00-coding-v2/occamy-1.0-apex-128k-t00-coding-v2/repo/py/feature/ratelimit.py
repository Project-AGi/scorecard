"""Token-bucket rate limiter, per key (see SPEC.md)."""
import time
from collections import defaultdict


class RateLimiter:
    def __init__(self, capacity, refill_per_second, clock=None):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.clock = clock if clock is not None else time.monotonic
        self._buckets = {}

    def _bucket(self, key):
        if key not in self._buckets:
            self._buckets[key] = {
                "tokens": float(self.capacity),
                "last": self.clock(),
            }
        return self._buckets[key]

    def allow(self, key):
        if self.capacity == 0:
            return False
        now = self.clock()
        b = self._bucket(key)
        if self.refill_per_second > 0:
            elapsed = now - b["last"]
            b["tokens"] = min(self.capacity, b["tokens"] + elapsed * self.refill_per_second)
            b["last"] = now
        if b["tokens"] >= 1:
            b["tokens"] -= 1
            return True
        return False
