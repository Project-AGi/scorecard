import time
from rate_limiter import RateLimiter

def test_rate_limiter():
    # Create a rate limiter with capacity=3, refill=1 token/sec
    limiter = RateLimiter(capacity=3, refill_per_second=1)

    # First 3 requests should be allowed (bucket starts full)
    assert limiter.allow() == True, "First request should be allowed"
    assert limiter.allow() == True, "Second request should be allowed"
    assert limiter.allow() == True, "Third request should be allowed"

    # Fourth request should be denied (bucket empty)
    assert limiter.allow() == False, "Fourth request should be denied"

    # Wait 1 second for refill
    time.sleep(1)

    # After waiting, should have 1 token
    assert limiter.allow() == True, "After 1s wait, request should be allowed"

    # Wait another second
    time.sleep(1)

    # Should have refilled by 2 tokens (rate=1/sec, 2 sec wait)
    # So we should be able to allow 2 more requests
    assert limiter.allow() == True, "After 2s wait, first request should be allowed"
    assert limiter.allow() == True, "After 2s wait, second request should be allowed"
    # Third request should be denied since we only have 2 tokens
    assert limiter.allow() == False, "After 2s wait, third request should be denied"

    print("All tests passed!")

if __name__ == "__main__":
    test_rate_limiter()
