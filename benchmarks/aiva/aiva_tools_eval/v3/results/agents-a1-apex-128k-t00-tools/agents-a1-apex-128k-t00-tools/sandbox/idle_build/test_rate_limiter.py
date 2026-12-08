"""Test script for the token-bucket rate limiter."""
import time
from rate_limiter import RateLimiter


def test_basic_allow():
    """Test that allow() returns True when tokens are available."""
    limiter = RateLimiter(capacity=3, refill_per_second=1)
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is True
    print("✓ Basic allow test passed")


def test_bucket_empty():
    """Test that allow() returns False when bucket is empty."""
    limiter = RateLimiter(capacity=2, refill_per_second=1)
    # Drain the bucket
    assert limiter.allow() is True
    assert limiter.allow() is True
    # Next should be False
    assert limiter.allow() is False
    print("✓ Bucket empty test passed")


def test_refill():
    """Test that tokens refill over time."""
    limiter = RateLimiter(capacity=2, refill_per_second=2)
    # Drain the bucket
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is False
    # Wait for refill (0.5s at 2 tokens/sec = 1 token)
    time.sleep(0.5)
    assert limiter.allow() is True
    print("✓ Refill test passed")


def test_capacity_limit():
    """Test that tokens don't exceed capacity."""
    limiter = RateLimiter(capacity=3, refill_per_second=10)
    # Wait for full refill
    time.sleep(1)
    # Should have exactly capacity tokens
    assert limiter.tokens == 3
    print("✓ Capacity limit test passed")


if __name__ == "__main__":
    test_basic_allow()
    test_bucket_empty()
    test_refill()
    test_capacity_limit()
    print("\nAll tests passed!")
