import time
from rate_limiter import RateLimiter

def test_rate_limiter():
    print("Testing RateLimiter...")
    
    # Test 1: Initial tokens allow requests
    limiter = RateLimiter(capacity=3, refill_per_second=1)
    assert limiter.allow() == True, "Should allow first request"
    assert limiter.allow() == True, "Should allow second request"
    assert limiter.allow() == True, "Should allow third request"
    print("✓ Test 1 passed: Initial tokens allow requests")
    
    # Test 2: Bucket empty denies requests
    assert limiter.allow() == False, "Should deny when bucket empty"
    print("✓ Test 2 passed: Bucket empty denies requests")
    
    # Test 3: Tokens refill over time
    time.sleep(1.5)  # Wait for refill
    assert limiter.allow() == True, "Should allow after refill"
    print("✓ Test 3 passed: Tokens refill over time")
    
    # Test 4: Burst smoothing
    limiter2 = RateLimiter(capacity=5, refill_per_second=2)
    # Consume all tokens
    for i in range(5):
        assert limiter2.allow() == True
    assert limiter2.allow() == False
    # Wait for partial refill
    time.sleep(0.5)
    # Should have ~1 token (0.5 * 2 = 1)
    assert limiter2.allow() == True
    print("✓ Test 4 passed: Burst smoothing works")
    
    print("\nAll tests passed! RateLimiter works correctly.")

if __name__ == "__main__":
    test_rate_limiter()
