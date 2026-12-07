"""Tests proving the token-bucket rate limiter works."""

import time
from rate_limiter import RateLimiter


def test_capacity_burst():
    # A bucket of 3 should allow exactly 3 immediate requests, then deny.
    rl = RateLimiter(capacity=3, refill_per_second=1)
    results = [rl.allow() for _ in range(5)]
    assert results == [True, True, True, False, False], results
    print("PASS: capacity burst -> 3 allowed, rest denied")


def test_refill_over_time():
    # Empty a bucket, wait, and confirm tokens refill.
    rl = RateLimiter(capacity=2, refill_per_second=100)
    assert rl.allow() and rl.allow()
    assert rl.allow() is False
    time.sleep(0.05)  # ~5 tokens worth at 100/s, capped at capacity
    assert rl.allow() is True
    print("PASS: bucket refills over time")


def test_capacity_not_exceeded():
    # Refill must never push the bucket above capacity.
    rl = RateLimiter(capacity=5, refill_per_second=1000)
    rl.allow()
    rl.allow()
    time.sleep(0.1)
    # Even with a huge refill, only 5 should be available.
    allowed = sum(1 for _ in range(10) if rl.allow())
    assert allowed == 5, allowed
    print("PASS: refill capped at capacity")


def test_zero_refill_never_refills():
    rl = RateLimiter(capacity=2, refill_per_second=0)
    assert rl.allow() and rl.allow()
    time.sleep(0.05)
    assert rl.allow() is False
    print("PASS: zero refill rate stays empty")


if __name__ == "__main__":
    test_capacity_burst()
    test_refill_over_time()
    test_capacity_not_exceeded()
    test_zero_refill_never_refills()
    print("ALL TESTS PASSED")
