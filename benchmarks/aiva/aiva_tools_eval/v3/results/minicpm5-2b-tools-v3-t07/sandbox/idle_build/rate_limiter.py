import time


class RateLimiter:
    """A token-bucket rate limiter.

    Parameters
    ----------
    capacity : int
        Maximum number of tokens (burst capacity) the bucket can hold.
    refill_per_second : float
        Tokens are refilled at this rate (tokens per second).
    """

    def __init__(self, capacity: int, refill_per_second: float):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.bucket = capacity
        self.last = time.time()

    def allow(self) -> bool:
        """Return True if a request may proceed (a token is available), else False.

        Tokens are refilled between calls based on elapsed time.
        """
        now = time.time()
        elapsed = now - self.last
        self.bucket = min(self.capacity, self.bucket + elapsed * self.refill_per_second)
        self.last = now

        if self.bucket >= 1:
            self.bucket -= 1
            return True
        return False
