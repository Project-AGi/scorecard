"""Token-bucket rate limiter."""
import time
import threading


class RateLimiter:
    """Token bucket rate limiter.

    Args:
        capacity: Maximum number of tokens in the bucket.
        refill_per_second: Number of tokens added per second.
    """

    def __init__(self, capacity: int, refill_per_second: float):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self._bucket = float(capacity)
        self._last_refill = time.monotonic()
        self._lock = threading.Lock()

    def _refill(self):
        """Refill tokens based on elapsed time."""
        now = time.monotonic()
        elapsed = now - self._last_refill
        if elapsed >= 0:
            self._bucket = min(self.capacity, self._bucket + elapsed * self.refill_per_second)
            self._last_refill = now

    def allow(self) -> bool:
        """Check if a request may proceed.

        Refills the bucket first, then consumes one token if available.
        Returns True if the request is allowed, False otherwise.
        """
        with self._lock:
            self._refill()
            if self._bucket >= 1.0:
                self._bucket -= 1.0
                return True
            return False

    def wait_for_token(self, timeout: float = None) -> bool:
        """Wait until a token is available, or timeout.

        Args:
            timeout: Maximum seconds to wait. None means wait forever.

        Returns:
            True if a token was acquired, False if timeout occurred.
        """
        deadline = None
        if timeout is not None:
            deadline = time.monotonic() + timeout

        while True:
            with self._lock:
                self._refill()
                if self._bucket >= 1.0:
                    self._bucket -= 1.0
                    return True
            if deadline is not None and time.monotonic() >= deadline:
                return False
            time.sleep(0.001)  # 1 ms

    def remaining(self) -> float:
        """Return the current number of tokens in the bucket."""
        with self._lock:
            self._refill()
            return self._bucket
