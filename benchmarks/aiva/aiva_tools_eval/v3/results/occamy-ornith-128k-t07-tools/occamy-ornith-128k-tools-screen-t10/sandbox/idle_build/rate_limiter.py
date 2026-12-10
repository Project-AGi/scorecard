"""A token-bucket rate limiter.

How a token bucket works
------------------------
The limiter holds a "bucket" that can contain up to `capacity` tokens.
Tokens are refilled continuously at `refill_per_second` tokens per second,
capped at the capacity. Every request that passes through `allow()`
consumes exactly one token. If the bucket has at least one token, the
request is allowed; if the bucket is empty, the request is denied
(becomes a point where the caller may block/wait).

This smooths short bursts of traffic (the bucket absorbs them) while still
enforcing the long-run average rate set by `refill_per_second`.
"""

import threading
import time


class RateLimiter:
    """Token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold (max N).
        refill_per_second: Rate at which tokens are added to the bucket (R).
    """

    def __init__(self, capacity, refill_per_second):
        if capacity < 0:
            raise ValueError("capacity must be >= 0")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be >= 0")

        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self._bucket = float(capacity)
        self._last_refill = time.monotonic()
        self._lock = threading.Lock()

    def _refill(self, now):
        """Add accrued tokens to the bucket, capped at capacity."""
        elapsed = now - self._last_refill
        if elapsed > 0 and self.refill_per_second > 0:
            added = elapsed * self.refill_per_second
            self._bucket = min(self.capacity, self._bucket + added)
        self._last_refill = now

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty.

        Consumes one token on success. Thread-safe.
        """
        with self._lock:
            now = time.monotonic()
            self._refill(now)
            if self._bucket >= 1.0:
                self._bucket -= 1.0
                return True
            return False

    def allow_n(self, n):
        """Return True if *n* tokens are available, consuming them.

        Useful for requests that require multiple tokens. Thread-safe.
        """
        if n < 0:
            raise ValueError("n must be >= 0")
        with self._lock:
            now = time.monotonic()
            self._refill(now)
            if self._bucket >= float(n):
                self._bucket -= float(n)
                return True
            return False
