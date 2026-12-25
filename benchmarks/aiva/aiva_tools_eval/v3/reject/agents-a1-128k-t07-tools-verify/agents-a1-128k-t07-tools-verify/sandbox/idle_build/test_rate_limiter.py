import time
from rate_limiter import RateLimiter

def test_rate_limiter():
    # Test 1: Initial tokens should allow requests
    limiter = RateLimiter(capacity=3, refill_per_second=1)
    assert limiter.allow() == True, "First request should be allowed"
    assert limiter.allow() == True, "Second request should be allowed"
    assert limiter.allow() == True, "Third request should be allowed"
    assert limiter.allow() == False, "Fourth request should be denied (bucket empty)"

    # Test 2: Wait for refill
    time.sleep(1)  # Wait 1 second, should refill by 1 token
    assert limiter.allow() == True, "After 1 second, should be allowed"

    # Test 3: Burst then wait
    limiter2 = RateLimiter(capacity=5, refill_per_second=2)
    # Consume all tokens
    for i in range(5):
        assert limiter2.allow() == True
    assert limiter2.allow() == False
    # Wait 0.5 seconds, should refill 1 token
    time.sleep(0.5)
    assert limiter2.allow() == True
    # Wait more, should be able to get more
    time.sleep(1)
    # Should have refilled more
    assert limiter2.allow() == True

    print("All tests passed!")

if __name__ == "__main__":
    test_rate_limiter()
