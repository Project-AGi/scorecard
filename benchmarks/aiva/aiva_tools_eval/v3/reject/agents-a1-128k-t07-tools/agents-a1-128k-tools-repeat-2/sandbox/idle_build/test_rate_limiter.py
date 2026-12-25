import time
from rate_limiter import RateLimiter

def test_basic_allow():
    """Test that allow() returns True when bucket has tokens."""
    limiter = RateLimiter(capacity=5, refill_per_second=1)
    for i in range(5):
        result = limiter.allow()
        assert result is True, f"Expected True on request {i+1}"
    print("✓ test_basic_allow passed")

def test_empty_bucket():
    """Test that allow() returns False when bucket is empty."""
    limiter = RateLimiter(capacity=2, refill_per_second=0.1)
    # Drain the bucket
    limiter.allow()
    limiter.allow()
    # Now bucket should be empty (or nearly)
    time.sleep(0.5)  # Wait a bit
    result = limiter.allow()
    assert result is False, "Expected False when bucket is empty"
    print("✓ test_empty_bucket passed")

def test_token_refill():
    """Test that tokens refill over time."""
    limiter = RateLimiter(capacity=3, refill_per_second=10)
    # Drain the bucket
    limiter.allow()
    limiter.allow()
    limiter.allow()
    # Wait for refill
    time.sleep(0.5)  # Should refill 5 tokens (capped at 3)
    result = limiter.allow()
    assert result is True, "Expected True after waiting for refill"
    print("✓ test_token_refill passed")

def test_capacity_cap():
    """Test that bucket doesn't exceed capacity."""
    limiter = RateLimiter(capacity=3, refill_per_second=100)
    # Wait for full refill
    time.sleep(0.1)
    # Use all tokens
    limiter.allow()
    limiter.allow()
    limiter.allow()
    # Wait more time (shouldn't exceed capacity)
    time.sleep(0.5)
    # Should still be able to use exactly 3 tokens
    count = 0
    for _ in range(5):
        if limiter.allow():
            count += 1
    assert count == 3, f"Expected 3 tokens available, got {count}"
    print("✓ test_capacity_cap passed")

if __name__ == "__main__":
    test_basic_allow()
    test_empty_bucket()
    test_token_refill()
    test_capacity_cap()
    print("\n=== All tests passed! ===")
