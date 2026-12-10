"""Test script for the token-bucket rate limiter."""
import time
from rate_limiter import RateLimiter


def test_initial_allow():
    """Test that the first request is allowed (bucket starts full)."""
    limiter = RateLimiter(capacity=3, refill_per_second=1)
    assert limiter.allow() is True, "First token should be available"
    assert limiter.allow() is True, "Second token should be available"
    assert limiter.allow() is True, "Third token should be available"
    print("✓ Initial allow test passed")


def test_empty_bucket():
    """Test that allow() returns False when bucket is empty."""
    limiter = RateLimiter(capacity=2, refill_per_second=1)
    limiter.allow()
    limiter.allow()
    # Bucket should be empty now
    assert limiter.allow() is False, "Fourth token should be denied when bucket empty"
    print("✓ Empty bucket test passed")


def test_refill():
    """Test that tokens refill over time."""
    limiter = RateLimiter(capacity=2, refill_per_second=10)
    # Drain the bucket
    limiter.allow()
    limiter.allow()
    assert limiter.allow() is False, "Bucket should be empty"
    # Wait for refill (0.2s at 10 tokens/s = 2 tokens)
    time.sleep(0.25)
    assert limiter.allow() is True, "After waiting, token should be available"
    print("✓ Refill test passed")


def test_capacity_limit():
    """Test that tokens don't exceed capacity."""
    limiter = RateLimiter(capacity=3, refill_per_second=100)
    # Drain and wait a long time
    limiter.allow()
    limiter.allow()
    limiter.allow()
    time.sleep(0.5)
    # Should still have at most capacity tokens
    count = 0
    while limiter.allow():
        count += 1
    assert count == 3, f"Should get exactly 3 tokens (capacity), got {count}"
    print("✓ Capacity limit test passed")


def test_refill_rate():
    """Test that tokens refill at approximately the specified rate."""
    limiter = RateLimiter(capacity=10, refill_per_second=5)
    # Drain
    for _ in range(10):
        limiter.allow()
    # Wait 0.4s at 5 tokens/s = 2 tokens
    time.sleep(0.45)
    # Should be able to get about 2 tokens
    allowed = sum(1 for _ in range(10) if limiter.allow())
    assert 1 <= allowed <= 3, f"Expected ~2 tokens, got {allowed}"
    print("✓ Refill rate test passed")


if __name__ == "__main__":
    test_initial_allow()
    test_empty_bucket()
    test_refill()
    test_capacity_limit()
    test_refill_rate()
    print("\n✓✓✓ All tests passed! ✓✓✓")
