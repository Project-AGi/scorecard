import time

class RateLimiter:
    def __init__(self, capacity, refill_per_second):
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.bucket = capacity
        self.last_time = time.time()

    def allow(self):
        now = time.time()
        elapsed = now - self.last_time
        self.last_time = now

        # Refill tokens based on elapsed time
        refill = elapsed * self.refill_per_second
        self.bucket = min(self.capacity, self.bucket + refill)

        if self.bucket >= 1:
            self.bucket -= 1
            return True
        else:
            return False
