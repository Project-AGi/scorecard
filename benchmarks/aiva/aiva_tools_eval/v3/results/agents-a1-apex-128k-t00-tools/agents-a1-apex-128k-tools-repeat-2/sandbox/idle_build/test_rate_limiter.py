import time
from rate_limiter import RateLimiter

def test_rate_limiter():
    # Create a rate limiter with capacity 3 and refill 1 token per second
    rl = RateLimiter(capacity=3, refill_per_second=1)
    
    # Test 1: Should allow 3 consecutive requests (bucket starts full)
    results = []
    for _ in range(3):
        results.append(rl.allow())
    assert results == [True, True, True], f"Expected [True, True, True], got {results}"
    
    # Test 2: 4th request should be denied (bucket empty)
    results.append(rl.allow())
    assert results[-1] == False, f"Expected False, got {results[-1]}"
    
    # Test 3: Wait 1 second, should have 1 token again
    time.sleep(1.1)
    assert rl.allow() == True, "Should allow after refill"
    
    # Test 4: Wait 2 seconds, should have 2 tokens (but capacity is 3)
    time.sleep(2)
    # First two should succeed
    assert rl.allow() == True
    assert rl.allow() == True
    # Third should succeed if we have 2 tokens (we do)
    assert rl.allow() == False  # Now bucket has 1 token, then we take it, so next is False
    
    print("All tests passed!")

if __name__ == "__main__":
    test_rate_limiter()
