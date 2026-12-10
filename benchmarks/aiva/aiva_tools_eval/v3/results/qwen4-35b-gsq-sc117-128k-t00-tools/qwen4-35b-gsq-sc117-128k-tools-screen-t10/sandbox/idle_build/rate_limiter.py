"""Token-bucket rate limiter.

The limiter holds a bucket that can contain up to `capacity` tokens.
Tokens refill continuously at `refill_per_second`. Each call to `allow()`
consumes one token if one is available (returns True); otherwise the
request is rejected (returns False). This permits short bursts up to
`capacity` while enforcing an average rate of `refill_per_second`
requests per second.

Algorithm (per request):
    refill = (now - last) * refill_per_second
    tokens = min(capacity, tokens + refill)
    last   = now
    if tokens >= 1: tokens -= 1; ALLOW
    else: DENY
"""

import time


class RateLimiter:
    """A token-bucket rate limiter.

    Args:
        capacity: maximum number of tokens the bucket can hold
                  (and thus the max burst size).
        refill_per_second: rate at which tokens are added back.
        _time: optional clock function (defaults to time.monotonic);
               injectable for deterministic tests.
    """

    def __init__(self, capacity, refill_per_second, _time=None):
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self.tokens = float(capacity)           # start with a full bucket
        self._clock = _time or time.monotonic
        self._last = self._clock()

    def allow(self):
        """Return True if a request may proceed, False if the bucket is empty."""
        now = self._clock()
        elapsed = now - self._last
        if elapsed > 0:
            self._last = now
            self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_per_second)
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False