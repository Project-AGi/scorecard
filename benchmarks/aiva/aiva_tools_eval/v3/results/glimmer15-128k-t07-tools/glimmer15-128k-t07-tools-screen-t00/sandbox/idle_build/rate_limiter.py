"""Token-bucket rate limiter.

A token bucket holds up to ``capacity`` tokens. Each allowed request
consumes one token. Tokens refill continuously at ``refill_per_second``
tokens per second, capped at ``capacity``. Refill is computed lazily
on each ``allow()`` call from the elapsed time since the last call,
so no background thread or timer is needed.

The bucket starts full, matching the pseudocode in
``notes/rate_limiting_pseudocode.txt``.
"""

import time


class RateLimiter:
    """Token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold
            (the burst size). Must be >= 0.
        refill_per_second: Rate at which tokens refill, in tokens
            per second. Must be >= 0.
    """

    def __init__(self, capacity, refill_per_second, *, _clock=time.monotonic):
        if capacity < 0:
            raise ValueError("capacity must be >= 0")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be >= 0")
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self._tokens = float(capacity)  # bucket starts full
        self._last_refill = _clock()
        self._clock = _clock

    def _refill(self):
        """Add tokens earned since the last refill, capped at capacity."""
        now = self._clock()
        elapsed = now - self._last_refill
        if elapsed > 0:
            self._tokens = min(
                self.capacity,
                self._tokens + elapsed * self.refill_per_second,
            )
            self._last_refill = now

    def allow(self):
        """Return True if a request may proceed, False if bucket is empty.

        Refills the bucket first, then consumes one token if at least
        one whole token is available.
        """
        self._refill()
        if self._tokens >= 1:
            self._tokens -= 1
            return True
        return False

    @property
    def tokens(self):
        """Current token count after a lazy refill (read-only view)."""
        self._refill()
        return self._tokens
