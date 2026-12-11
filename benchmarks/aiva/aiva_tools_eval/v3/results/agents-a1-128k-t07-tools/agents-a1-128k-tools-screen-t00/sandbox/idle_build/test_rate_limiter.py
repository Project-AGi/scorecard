import time
from rate_limiter import RateLimiter

def test_rate_limiter():
    print("Testing RateLimiter with capacity=3, refill_per_second=1")
    limiter = RateLimiter(capacity=3, refill_per_second=1)

    # Initially bucket should be full
    print("Initial state: bucket=3")

    # Consume all tokens
    for i in range(5):
        result = limiter.allow()
        print(f"Request {i+1}: {'ALLOWED' if result else 'DENIED'}")

    # Wait for refill
    print("\nWaiting 2 seconds for refill...")
    time.sleep(2)

    # Should have refilled
    print("After wait:")
    for i in range(3):
        result = limiter.allow()
        print(f"Request {i+1}: {'ALLOWED' if result else 'DENIED'}")

    print("\nTest complete!")

if __name__ == "__main__":
    test_rate_limiter()
