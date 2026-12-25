"""Token-bucket rate limiter.

A token bucket holds up to `capacity` tokens. Tokens refill continuously at
`refill_per_second`. Each request consumes one token; when the bucket is empty
the request is denied (allow() returns False). This smooths bursts while
enforcing a steady average rate.
"""

import time


class RateLimiter:
    """Token-bucket rate limiter.

    Args:
        capacity: Maximum number of tokens the bucket can hold (burst size).
        refill_per_second: Rate R at which tokens are added back to the bucket.
    """

    def __init__(self, capacity: int, refill_per_second: float,
                 _clock=time.monotonic):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        if refill_per_second <= 0:
            raise ValueError("refill_per_second must be > 0")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._bucket = float(capacity)
        self._last = _clock()
        self._clock = _clock

    def _refill(self) -> None:
        now = self._clock()
        elapsed = now - self._last
        if elapsed > 0:
            self._bucket = min(self.capacity,
                               self._bucket + elapsed * self.refill_per_second)
            self._last = now

    def allow(self) -> bool:
        """Return True if the request may proceed (token consumed), else False."""
        self._refill()
        if self._bucket >= 1:
            self._bucket -= 1
            return True
        return False


if __name__ == "__main__":
    limiter = RateLimiter(capacity=3, refill_per_second=1)
    for i in range(5):
        print(f"request {i + 1}: allowed={limiter.allow()}")
