"""Token-bucket rate limiter.

Implements RateLimiter per SPEC.md: token bucket, per key, with an
injectable clock. A new key starts with `capacity` tokens; tokens
refill continuously at `refill_per_second`, capped at `capacity`.
allow() consumes one token and returns True when the bucket has
>= 1 token, otherwise returns False without consuming.
"""
import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second, clock=None):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._clock = clock if clock is not None else time.monotonic
        self._buckets = {}  # key -> [tokens, last_time]

    def allow(self, key):
        now = self._clock()
        bucket = self._buckets.get(key)
        if bucket is None:
            bucket = [self.capacity, now]  # new key starts full
            self._buckets[key] = bucket
        tokens, last = bucket
        # Refill continuously, capped at capacity.
        tokens = min(self.capacity,
                     tokens + (now - last) * self.refill_per_second)
        bucket[0] = tokens
        bucket[1] = now
        if tokens >= 1:
            bucket[0] = tokens - 1
            return True
        return False
