"""Test script for the token-bucket rate limiter."""
import time
from rate_limiter import RateLimiter


def test_basic_allow():
    """Test that requests are allowed when tokens are available."""
    limiter = RateLimiter(capacity=3, refill_per_second=1)
    assert limiter.allow() == True
    assert limiter.allow() == True
    assert limiter.allow() == True
    print("✓ Basic allow test passed")


def test_bucket_empty():
    """Test that requests are denied when bucket is empty."""
    limiter = RateLimiter(capacity=2, refill_per_second=1)
    # Drain the bucket
    limiter.allow()
    limiter.allow()
    # Next should be denied
    assert limiter.allow() == False
    print("✓ Bucket empty test passed")


def test_refill_over_time():
    """Test that tokens refill over time."""
    limiter = RateLimiter(capacity=2, refill_per_second=1)
    # Drain the bucket
    limiter.allow()
    limiter.allow()
    assert limiter.allow() == False
    # Wait for refill
    time.sleep(1.5)
    # Should have refilled enough to allow one request
    assert limiter.allow() == True
    print("✓ Refill over time test passed")


def test_capacity_limit():
    """Test that tokens don't exceed capacity."""
    limiter = RateLimiter(capacity=2, refill_per_second=10)
    # Wait for full refill
    time.sleep(1)
    # Should still be at capacity
    assert limiter.tokens <= 2
    assert limiter.tokens > 1  # Should be close to capacity
    print("✓ Capacity limit test passed")


def test_high_refill_rate():
    """Test that high refill rate allows sustained requests."""
    limiter = RateLimiter(capacity=5, refill_per_second=10)
    # Should allow several requests
    for _ in range(5):
        assert limiter.allow() == True
    # After draining, should be denied
    assert limiter.allow() == False
    print("✓ High refill rate test passed")


def test_low_refill_rate():
    """Test that low refill rate restricts requests."""
    limiter = RateLimiter(capacity=3, refill_per_second=0.5)
    # Drain initial tokens
    limiter.allow()
    limiter.allow()
    limiter.allow()
    # Should be denied
    assert limiter.allow() == False
    # Wait for partial refill (0.5 tokens per second)
    time.sleep(1)
    # Should have 0.5 tokens, still not enough for a full token
    assert limiter.allow() == False
    print("✓ Low refill rate test passed")


def test_positive_values():
    """Test that positive values are required."""
    try:
        RateLimiter(capacity=0, refill_per_second=1)
        assert False, "Should have raised ValueError"
    except ValueError:
        pass
    try:
        RateLimiter(capacity=1, refill_per_second=0)
        assert False, "Should have raised ValueError"
    except ValueError:
        pass
    print("✓ Positive values test passed")


if __name__ == "__main__":
    print("Running rate limiter tests...")
    test_basic_allow()
    test_bucket_empty()
    test_refill_over_time()
    test_capacity_limit()
    test_high_refill_rate()
    test_low_refill_rate()
    test_positive_values()
    print("\n✓ All tests passed!")
