import time
from rate_limiter import RateLimiter

def test_rate_limiter():
    # Create a rate limiter with capacity 3 and refill 1 token per second
    rl = RateLimiter(capacity=3, refill_per_second=1)

    # Test 1: Should allow 3 requests immediately (bucket starts full)
    results = []
    for _ in range(3):
        results.append(rl.allow())
    print("Test 1 - Initial burst:", results)
    assert results == [True, True, True], "Expected 3 True"

    # Test 2: 4th request should be denied (bucket empty)
    results.append(rl.allow())
    print("Test 2 - 4th request:", results)
    assert results[-1] == False, "Expected False"

    # Test 3: Wait 1 second, then request should succeed
    time.sleep(1)
    result = rl.allow()
    print("Test 3 - After 1s wait:", result)
    assert result == True, "Expected True"

    # Test 4: Wait 2 seconds, should have 2 tokens (since bucket was 0 after Test 3)
    time.sleep(2)
    r1 = rl.allow()
    r2 = rl.allow()
    r3 = rl.allow()
    print("Test 4 - After 2s wait:", [r1, r2, r3])
    assert r1 and r2 and not r3, "Expected 2 True, 1 False"

    print("All tests passed!")

if __name__ == "__main__":
    test_rate_limiter()
