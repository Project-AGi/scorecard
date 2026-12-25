"""Token-bucket rate limiter.

A token-bucket rate limiter holds a bucket of tokens (max capacity). Each
request consumes one token. Tokens refill at ``refill_per_second`` per second.
If the bucket is empty, the request is rejected. This smooths bursts while
enforcing an average rate.
"""

import time


class RateLimiter:
    """A simple token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold.
        refill_per_second: Number of tokens added per second.
    """

    def __init__(self, capacity, refill_per_second):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._bucket = float(capacity)  # start full
        self._last = time.monotonic()

    def _refill(self, now):
        """Add tokens accrued since the last update, capped at capacity."""
        elapsed = now - self._last
        if elapsed > 0:
            self._bucket = min(self.capacity, self._bucket + elapsed * self.refill_per_second)
            self._last = now

    def allow(self):
        """Return True if a request may proceed, else False.

        Consumes one token when allowed (i.e. the bucket holds at least one
        whole token). Fractional accrued tokens are retained for later use.
        """
        now = time.monotonic()
        self._refill(now)
        if self._bucket >= 1:
            self._bucket -= 1
            return True
        return False


if __name__ == "__main__":
    # Basic smoke test
    limiter = RateLimiter(capacity=3, refill_per_second=1)
    print("Consume the initial 3 tokens:", limiter.allow(), limiter.allow(), limiter.allow())
    print("4th should be denied (bucket empty):", limiter.allow())
