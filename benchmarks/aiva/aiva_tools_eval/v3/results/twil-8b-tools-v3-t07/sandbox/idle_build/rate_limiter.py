import time

class RateLimiter:
    def __init__(self, capacity: int, refill_per_second: float):
        """
        Token bucket rate limiter.
        
        capacity: maximum number of tokens in the bucket
        refill_per_second: tokens added per second
        """
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.tokens = capacity  # Start full
        self.last_refill_time = time.time()
    
    def allow(self) -> bool:
        """
        Check if a request may proceed.
        Returns True if at least one token is available (consumes one token),
        False if no tokens are available (no token consumed).
        """
        now = time.time()
        # Refill tokens since last check
        elapsed = now - self.last_refill_time
        new_tokens = elapsed * self.refill_per_second
        self.tokens = min(self.capacity, self.tokens + new_tokens)
        self.last_refill_time = now
        
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False
