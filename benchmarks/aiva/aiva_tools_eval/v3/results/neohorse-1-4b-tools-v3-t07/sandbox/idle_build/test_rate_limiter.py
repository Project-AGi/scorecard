"""Test script for rate_limiter.py token bucket implementation."""
import time
import threading
import sys

from rate_limiter import RateLimiter


def test_basic_allow():
    """Test that a bucket with enough capacity allows requests."""
    limiter = RateLimiter(capacity=5, refill_per_second=10.0)
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is False
    print("test_basic_allow PASSED")


def test_empty_bucket():
    """Test that an empty bucket denies requests."""
    limiter = RateLimiter(capacity=1, refill_per_second=100.0)
    # Consume the single token
    limiter.allow()
    assert limiter.allow() is False
    # Refill should happen quickly
    time.sleep(0.05)  # 50ms should add at least 5 tokens
    assert limiter.allow() is True
    print("test_empty_bucket PASSED")


def test_refill_rate():
    """Test that tokens refill at the specified rate."""
    limiter = RateLimiter(capacity=10, refill_per_second=10.0)
    # Drain the bucket
    for _ in range(10):
        limiter.allow()
    assert limiter.allow() is False

    # Wait 0.5 seconds -> should add ~5 tokens
    start = time.monotonic()
    time.sleep(0.5)
    elapsed = time.monotonic() - start
    remaining = limiter.remaining()
    # Allow some tolerance
    expected = 5.0
    assert remaining >= expected - 0.5, f"Expected ~{expected} tokens, got {remaining}"
    print("test_refill_rate PASSED")


def test_capacity_limit():
    """Test that the bucket never exceeds capacity."""
    limiter = RateLimiter(capacity=5, refill_per_second=100.0)
    # Wait a long time to let it refill to max
    time.sleep(1.0)
    remaining = limiter.remaining()
    assert remaining <= limiter.capacity, f"Bucket exceeded capacity: {remaining} > {limiter.capacity}"
    print("test_capacity_limit PASSED")


def test_concurrent_requests():
    """Test thread-safe behavior under concurrent requests."""
    limiter = RateLimiter(capacity=100, refill_per_second=0.0)
    results = []

    def worker():
        ok = limiter.wait_for_token(timeout=0.1)
        results.append(ok)

    threads = []
    for _ in range(100):
        t = threading.Thread(target=worker)
        t.start()
        threads.append(t)

    for t in threads:
        t.join()

    allowed = sum(1 for r in results if r)
    denied = sum(1 for r in results if not r)
    # Exactly 100 should be allowed (100 threads competing for 100 tokens, all at t=0)
    assert allowed == 100, f"Expected 100 allowed, got {allowed}"
    print("test_concurrent_requests PASSED")


def main():
    print("Running rate limiter tests...\n")

    test_basic_allow()
    test_empty_bucket()
    test_refill_rate()
    test_capacity_limit()
    test_concurrent_requests()

    print("\nAll tests PASSED!")


if __name__ == "__main__":
    main()
