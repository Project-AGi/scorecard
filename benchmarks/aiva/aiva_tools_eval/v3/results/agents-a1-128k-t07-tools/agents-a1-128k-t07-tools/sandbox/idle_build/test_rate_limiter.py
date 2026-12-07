import time
from rate_limiter import RateLimiter

def test_rate_limiter():
    print("Testing RateLimiter...")
    limiter = RateLimiter(capacity=3, refill_per_second=1)

    # Consume all tokens
    print("Making 3 requests (should all succeed)...")
    for i in range(3):
        result = limiter.allow()
        print(f"  Request {i+1}: {result}")
        assert result is True, f"Expected True for request {i+1}"

    # Try to consume more tokens (should fail)
    print("Making 4th request (should fail, bucket empty)...")
    result = limiter.allow()
    print(f"  Request 4: {result}")
    assert result is False, "Expected False for 4th request"

    # Wait for refill
    print("Waiting 1 second for bucket to refill...")
    time.sleep(1)

    print("Making request after refill (should succeed)...")
    result = limiter.allow()
    print(f"  Request after refill: {result}")
    assert result is True, "Expected True after refill"

    print("\nAll tests passed!")

if __name__ == "__main__":
    test_rate_limiter()
