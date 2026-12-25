from rate_limiter import RateLimiter

def test_allow():
    # Simple case: capacity=1, refill_per_second=0 (no refill).
    rl = RateLimiter(capacity=1, refill_per_second=0)
    assert rl.allow() == True   # bucket starts at 1, allow consumes it -> True
    assert rl.allow() == False  # bucket now 0 -> False
    print("Test 1 passed: single token allow then deny.")

    # Another case: capacity=2, no refill. First two allow should succeed? Let's check.
    # At init bucket=2. First allow: bucket>=1 -> bucket=1, return True.
    # Second allow: bucket=1 -> bucket>=1 -> bucket=0, return True.
    rl2 = RateLimiter(capacity=2, refill_per_second=0)
    assert rl2.allow() == True
    assert rl2.allow() == True
    assert rl2.allow() == False  # bucket now 0
    print("Test 2 passed: capacity=2 allows twice then denies.")

if __name__ == "__main__":
    test_allow()
    print("All tests passed.")
