import time
from rate_limiter import RateLimiter

def test_rate_limiter():
    print("Testing RateLimiter with capacity=3, refill_per_second=1")
    limiter = RateLimiter(capacity=3, refill_per_second=1)

    # Test 1: Should allow first 3 requests (bucket starts full)
    print("\nTest 1: First 3 requests (should all be allowed)")
    for i in range(3):
        result = limiter.allow()
        print(f"  Request {i+1}: {'ALLOWED' if result else 'DENIED'}")
        assert result == True, f"Request {i+1} should be allowed"

    # Test 2: 4th request should be denied (bucket empty)
    print("\nTest 2: 4th request (should be denied)")
    result = limiter.allow()
    print(f"  Request 4: {'ALLOWED' if result else 'DENIED'}")
    assert result == False, "Request 4 should be denied"

    # Test 3: Wait 1 second, then request should be allowed (1 token refilled)
    print("\nTest 3: Wait 1 second, then request (should be allowed)")
    time.sleep(1.1)
    result = limiter.allow()
    print(f"  Request 5: {'ALLOWED' if result else 'DENIED'}")
    assert result == True, "Request 5 should be allowed after refill"

    # Test 4: Immediately after, should be denied again
    print("\nTest 4: Request immediately after (should be denied)")
    result = limiter.allow()
    print(f"  Request 6: {'ALLOWED' if result else 'DENIED'}")
    assert result == False, "Request 6 should be denied"

    # Test 5: Wait 3 seconds, bucket should be full (capacity=3)
    print("\nTest 5: Wait 3 seconds, then 3 requests (all should be allowed)")
    time.sleep(3.1)
    for i in range(3):
        result = limiter.allow()
        print(f"  Request {7+i}: {'ALLOWED' if result else 'DENIED'}")
        assert result == True, f"Request {7+i} should be allowed"

    print("\n✅ All tests passed!")

if __name__ == "__main__":
    test_rate_limiter()
