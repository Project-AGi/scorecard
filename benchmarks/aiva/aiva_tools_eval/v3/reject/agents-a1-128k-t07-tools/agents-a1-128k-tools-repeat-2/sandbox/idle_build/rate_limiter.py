import time

class RateLimiter:
    def __init__(self, capacity, refill_per_second):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.bucket = capacity
        self.last_refill = time.time()

    def allow(self):
        now = time.time()
        # Calculate tokens to add based on elapsed time
        elapsed = now - self.last_refill
        tokens_to_add = elapsed * self.refill_per_second
        self.bucket = min(self.capacity, self.bucket + tokens_to_add)
        self.last_refill = now

        if self.bucket >= 1:
            self.bucket -= 1
            return True
        return False
