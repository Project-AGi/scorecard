"""A token-bucket rate limiter.

How a token bucket works (see notes/rate_limiting.txt):
  * The bucket holds up to `capacity` tokens (max N).
  * Tokens refill at `refill_per_second` tokens per second (rate R).
  * Each allowed request consumes exactly one token.
  * If the bucket is empty, the request is denied.

This smooths short bursts of traffic (drawn from the bucket) while still
enforcing the long-term average rate R, because the bucket can only refill
at R tokens per second.

Pseudocode (from notes/rate_limiting_pseudocode.txt), implemented below:
  bucket = N; last = now
  on request:
      refill = (now - last) * R
      bucket = min(N, bucket + refill)   # capped at capacity
      last = now
      if bucket >= 1:
          bucket -= 1; allow
      else:
          deny
"""

import time


class RateLimiter:
    """Token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold (max N).
        refill_per_second: Rate at which tokens are added, per second (rate R).
    """

    def __init__(self, capacity, refill_per_second):
        if capacity < 0:
            raise ValueError("capacity must be >= 0")
        if refill_per_second < 0:
            raise ValueError("refill_per_second must be >= 0")
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self._bucket = float(capacity)  # start with a full bucket
        self._last = time.monotonic()

    def _refill(self):
        """Replenish tokens based on elapsed time, capped at capacity."""
        now = time.monotonic()
        elapsed = now - self._last
        if elapsed > 0 and self.refill_per_second > 0:
            added = elapsed * self.refill_per_second
            self._bucket = min(self.capacity, self._bucket + added)
        self._last = now

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty.

        Each call refills the bucket for elapsed time, then consumes one token
        if one is available.
        """
        self._refill()
        if self._bucket >= 1.0:
            self._bucket -= 1.0
            return True
        return False

    def reset(self):
        """Reset the bucket to full and the timer to now."""
        self._bucket = self.capacity
        self._last = time.monotonic()

    def __repr__(self):
        return (
            f"RateLimiter(capacity={self.capacity}, "
            f"refill_per_second={self.refill_per_second}, "
            f"tokens={self._bucket:.3f})"
        )
