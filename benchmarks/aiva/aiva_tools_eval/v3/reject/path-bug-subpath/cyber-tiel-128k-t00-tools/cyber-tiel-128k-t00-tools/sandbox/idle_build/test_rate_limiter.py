"""Tests for the token-bucket rate limiter."""

import time
from rate_limiter import RateLimiter


def test_capacity_burst():
    """A full bucket allows exactly `capacity` requests, then rejects."""
    rl = RateLimiter(capacity=5, refill_per_second=0)
    results = [rl.allow() for _ in range(5)]
    assert results == [True, True, True, True, True], results
    assert rl.allow() is False, "6th request should be rejected with no refill"


def test_empty_bucket_rejects():
    """A zero-capacity bucket always rejects."""
    rl = RateLimiter(capacity=0, refill_per_second=10)
    assert rl.allow() is False


def test_refill_over_time():
    """Tokens refill at the configured rate, capped at capacity."""
    rl = RateLimiter(capacity=2, refill_per_second=10)
    # Drain the bucket.
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    # Wait ~0.3s -> ~3 tokens available (capped at capacity 2).
    time.sleep(0.3)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # capped at capacity, so no overflow


def test_average_rate():
    """Over a long window, allow rate approaches refill_per_second."""
    rl = RateLimiter(capacity=1, refill_per_second=20)
    rl.allow()  # consume the initial token
    n = 0
    start = time.monotonic()
    while time.monotonic() - start < 1.0:
        if rl.allow():
            n += 1
    # ~20 tokens/sec for ~1s, minus the initial token.
    assert 15 <= n <= 22, f"expected ~20 allows, got {n}"


if __name__ == "__main__":
    test_capacity_burst()
    test_empty_bucket_rejects()
    test_refill_over_time()
    test_average_rate()
    print("All rate limiter tests passed.")
