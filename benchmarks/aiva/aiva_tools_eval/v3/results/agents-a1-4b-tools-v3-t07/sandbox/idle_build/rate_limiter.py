"""Token bucket rate limiter implementation."""

import time


class RateLimiter:
    """
    Token bucket rate limiter.
    
    Args:
        capacity: Maximum number of tokens in the bucket.
        refill_per_second: Number of tokens added per second.
    """
    
    def __init__(self, capacity: int, refill_per_second: float):
        if capacity <= 0:
            raise ValueError("Capacity must be positive")
        if refill_per_second <= 0:
            raise ValueError("Refill rate must be positive")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.bucket = capacity  # Start with full bucket
        self.last_refill = time.time()
    
    def allow(self) -> bool:
        """
        Check if a request may proceed.
        
        Returns:
            True if a token is available, False otherwise.
        """
        now = time.time()
        elapsed = now - self.last_refill
        
        # Refill tokens based on elapsed time
        if elapsed > 0:
            refill_amount = elapsed * self.refill_per_second
            self.bucket = min(self.capacity, self.bucket + refill_amount)
            self.last_refill = now
        
        if self.bucket >= 1:
            self.bucket -= 1
            return True
        
        return False
    
    def get_remaining(self) -> float:
        """Return the current number of tokens available."""
        now = time.time()
        elapsed = now - self.last_refill
        if elapsed > 0:
            refill_amount = elapsed * self.refill_per_second
            self.bucket = min(self.capacity, self.bucket + refill_amount)
            self.last_refill = now
        return self.bucket


def main():
    """Run a simple test of the rate limiter."""
    limiter = RateLimiter(capacity=5, refill_per_second=2.0)
    
    print("Testing RateLimiter with capacity=5, refill=2.0/s")
    print("=" * 50)
    
    # Initial 5 requests should all succeed
    for i in range(5):
        result = limiter.allow()
        print(f"Request {i+1}: {'ALLOWED' if result else 'REJECTED'}")
    
    # 6th request should be rejected (bucket empty)
    result = limiter.allow()
    print(f"Request 6: {'ALLOWED' if result else 'REJECTED'}")
    
    # Wait for some time to refill
    print("\nWaiting 2.5 seconds for refill...")
    time.sleep(2.5)
    
    # Now should have enough tokens for 4 more requests
    for i in range(4):
        result = limiter.allow()
        print(f"Request {7+i}: {'ALLOWED' if result else 'REJECTED'}")
    
    # 12th request should be rejected
    result = limiter.allow()
    print(f"Request 12: {'ALLOWED' if result else 'REJECTED'}")
    
    print("\nTest completed successfully!")


if __name__ == "__main__":
    main()
