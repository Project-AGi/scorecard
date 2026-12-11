"""Token-bucket rate limiter.

A token-bucket rate limiter holds a bucket of tokens (max `capacity`).
Each request takes one token. Tokens refill at `refill_per_second`.
If the bucket is empty, the request is rejected. This smooths bursts
while enforcing an average rate.
"""

import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._bucket = capacity
        self._last = time.monotonic()

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty.

        Refills the bucket based on elapsed time since the last call,
        then consumes one token if one is available.
        """
        now = time.monotonic()
        refill = (now - self._last) * self.refill_per_second
        self._bucket = min(self.capacity, self._bucket + refill)
        self._last = now

        if self._bucket >= 1:
            self._bucket -= 1
            return True
        return False
