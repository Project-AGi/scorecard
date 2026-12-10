"""A token-bucket rate limiter.

The token-bucket algorithm keeps a bucket of tokens that can hold up to
`capacity` tokens. Each request consumes one token. Tokens refill at a
steady `refill_per_second` rate, capped at the bucket capacity. When the
bucket is empty a request is rejected (or would wait), which smooths
bursts while enforcing an average rate over time.

Reference behaviour (see notes/rate_limiting_pseudocode.txt):

    bucket = N; last = now.
    On request: refill = (now - last) * R; bucket = min(N, bucket + refill); last = now.
    If bucket >= 1: bucket -= 1, allow. Else: deny (or wait).
"""

import time


class RateLimiter:
    """Token-bucket rate limiter.

    Parameters
    ----------
    capacity:
        Maximum number of tokens the bucket can hold (the burst size).
    refill_per_second:
        Rate at which tokens are added back to the bucket.

    An optional ``clock`` callable may be supplied for deterministic
    testing; it must return a monotonically increasing float of seconds.
    It defaults to :func:`time.monotonic`.
    """

    def __init__(self, capacity, refill_per_second, clock=time.monotonic):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be non-negative")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._clock = clock
        self._tokens = float(capacity)
        self._last = clock()

    def _refill(self, now):
        """Add tokens accrued since the last refill, capping at capacity."""
        elapsed = now - self._last
        if elapsed > 0:
            added = elapsed * self.refill_per_second
            self._tokens = min(self.capacity, self._tokens + added)
            self._last = now

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty."""
        now = self._clock()
        self._refill(now)
        if self._tokens >= 1:
            self._tokens -= 1
            return True
        return False

    @property
    def tokens(self):
        """Return the current token count (refilled up to now)."""
        now = self._clock()
        self._refill(now)
        return self._tokens
