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
        b = self._buckets.get(key)
        if b is None:
            b = (float(self.capacity), now)
            self._buckets[key] = b
            return b, now
        tokens, last = b
        elapsed = now - last
        if elapsed > 0:
            tokens = min(self.capacity, tokens + elapsed * self.refill_per_second)
        self._buckets[key] = (tokens, now)
        return (tokens, now), now

    def allow(self, key):
        if self.capacity == 0:
            return False
        (tokens, _), _ = self._bucket(key)
        if tokens >= 1.0:
            self._buckets[key] = (tokens - 1.0, self.clock())
            return True
        return False
