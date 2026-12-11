"""Test script for RateLimiter."""
import time
from rate_limiter import RateLimiter


def test_basic_allow():
    """Test that allow() returns True when tokens are available."""
    limiter = RateLimiter(capacity=5, refill_per_second=1)
    assert limiter.allow() is True, "First request should be allowed"
    assert limiter.allow() is True, "Second request should be allowed"
    print("test_basic_allow passed")


def test_bucket_empty():
    """Test that allow() returns False when bucket is empty."""
    limiter = RateLimiter(capacity=2, refill_per_second=0.1)
    # Consume all tokens
    assert limiter.allow() is True
    assert limiter.allow() is True
    # Next request should be denied
    assert limiter.allow() is False, "Bucket should be empty"
    print("test_bucket_empty passed")


def test_refill():
    """Test that tokens refill over time."""
    limiter = RateLimiter(capacity=2, refill_per_second=2)
    # Consume all tokens
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is False
    # Wait for refill
    time.sleep(1.0)
    assert limiter.allow() is True, "Tokens should have refilled"
    print("test_refill passed")


def test_capacity_limit():
    """Test that tokens don't exceed capacity."""
    limiter = RateLimiter(capacity=3, refill_per_second=10)
    # Wait for full refill
    time.sleep(1.0)
    # Allow multiple requests, but bucket should not exceed capacity
    for _ in range(5):
        if limiter.allow():
            pass
    # After consuming, tokens should be 0 or close
    assert limiter.tokens <= 1, "Should have consumed tokens"
    print("test_capacity_limit passed")


if __name__ == "__main__":
    test_basic_allow()
    test_bucket_empty()
    test_refill()
    test_capacity_limit()
    print("All tests passed!")
