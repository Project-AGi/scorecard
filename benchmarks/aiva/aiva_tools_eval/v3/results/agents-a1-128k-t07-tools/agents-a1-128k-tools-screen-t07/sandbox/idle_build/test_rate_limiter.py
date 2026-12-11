import time
from rate_limiter import RateLimiter

def test_rate_limiter():
    print("Testing token bucket rate limiter...")
    limiter = RateLimiter(capacity=3, refill_per_second=1)

    print("Initial state: bucket=3")
    print("Making 3 requests immediately:")
    for i in range(3):
        result = limiter.allow()
        print(f"  Request {i+1}: {'ALLOWED' if result else 'DENIED'}")

    print("Making 3 more requests (should be denied):")
    for i in range(3):
        result = limiter.allow()
        print(f"  Request {i+1}: {'ALLOWED' if result else 'DENIED'}")

    print("Waiting 2 seconds for refill...")
    time.sleep(2)

    print("Making 3 more requests after refill:")
    for i in range(3):
        result = limiter.allow()
        print(f"  Request {i+1}: {'ALLOWED' if result else 'DENIED'}")

    print("\nTest complete!")

if __name__ == "__main__":
    test_rate_limiter()
