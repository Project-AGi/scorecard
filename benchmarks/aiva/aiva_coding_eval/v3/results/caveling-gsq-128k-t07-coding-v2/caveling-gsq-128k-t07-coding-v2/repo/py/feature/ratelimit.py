"""Token-bucket rate limiter."""
import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second, clock=None):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.clock = clock if clock is not None else time.monotonic
        self._buckets = {}  # key -> (tokens, last_time)

    def _bucket(self, key):
        now = self.clock()
        if key not in self._buckets:
            self._buckets[key] = [float(self.capacity), now]
            return self._buckets[key]
        tokens, last = self._buckets[key]
        elapsed = now - last
        if elapsed > 0:
            tokens = min(float(self.capacity), tokens + elapsed * self.refill_per_second)
        self._buckets[key] = [tokens, now]
        return self._buckets[key]

    def allow(self, key):
        tokens, _ = self._bucket(key)
        if tokens >= 1.0:
            self._buckets[key][0] = tokens - 1.0
            return True
        return False
