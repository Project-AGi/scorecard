"""Token-bucket rate limiter.

A token bucket holds up to ``capacity`` tokens. Each request consumes
one token; tokens refill continuously at ``refill_per_second`` per
second, capped at ``capacity``. This allows short bursts up to the
bucket size while enforcing an average rate of ``refill_per_second``.

Algorithm (from notes/rate_limiting_pseudocode.txt):

    bucket = capacity; last = now
    On request:
        refill = (now - last) * refill_per_second
        bucket = min(capacity, bucket + refill)
        last = now
        if bucket >= 1: bucket -= 1; allow
        else: deny
"""

import time


class RateLimiter:
    """A token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold
            (the maximum burst size). Must be > 0.
        refill_per_second: Rate at which tokens refill, in tokens
            per second. Must be >= 0 (0 means no refill after the
            initial bucket is spent).
    """

    def __init__(self, capacity, refill_per_second):
        if capacity <= 0:
            raise ValueError("capacity must be > 0")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be >= 0")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._bucket = float(capacity)  # start full
        # Lazily set on first use, so an injected ``now`` (e.g. in
        # tests) and the default time.monotonic() clock both work.
        self._last = None

    @property
    def tokens(self):
        """Current token count, refilled up to now (read-only view)."""
        self._refill(time.monotonic())
        return self._bucket

    def _refill(self, now):
        if self._last is None:
            self._last = now
            return
        elapsed = now - self._last
        if elapsed > 0:
            self._bucket = min(
                self.capacity,
                self._bucket + elapsed * self.refill_per_second,
            )
            self._last = now

    def allow(self, now=None):
        """Return True if a request may proceed, False if denied.

        Consumes one token when allowed. ``now`` is an optional
        timestamp (defaults to ``time.monotonic()``); it exists so
        tests can advance time deterministically.
        """
        if now is None:
            now = time.monotonic()
        self._refill(now)
        if self._bucket >= 1:
            self._bucket -= 1
            return True
        return False

    def __repr__(self):
        return (
            f"RateLimiter(capacity={self.capacity!r}, "
            f"refill_per_second={self.refill_per_second!r})"
        )
