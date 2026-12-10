import time

class RateLimiter:
    def __init__(self, capacity, refill_per_second):
        if capacity <= 0 or refill_per_second <= 0:
            raise ValueError("capacity and refill_per_second must be positive")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.bucket = float(capacity)
        self.last_refill = time.time()

    def _refill(self):
        now = time.time()
        elapsed = now - self.last_refill
        refill = elapsed * self.refill_per_second
        self.bucket = min(self.capacity, self.bucket + refill)
        self.last_refill = now

    def allow(self):
        self._refill()
        if self.bucket >= 1.0:
            self.bucket -= 1.0
            return True
        return False

    def get_tokens(self):
        self._refill()
        return self.bucket
