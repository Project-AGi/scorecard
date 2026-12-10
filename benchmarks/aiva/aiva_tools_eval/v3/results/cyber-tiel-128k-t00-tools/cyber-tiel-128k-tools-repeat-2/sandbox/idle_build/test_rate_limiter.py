"""Tests for the token-bucket RateLimiter.

Run with: python3 test_rate_limiter.py
Exits 0 if all tests pass, 1 otherwise.
"""

import time
import sys

from rate_limiter import RateLimiter


def test_capacity_burst():
    """A full bucket allows exactly `capacity` requests, then denies."""
    limiter = RateLimiter(capacity=3, refill_per_second=0)
    results = [limiter.allow() for _ in range(5)]
    assert results == [True, True, True, False, False], results


def test_refill_over_time():
    """Tokens refill at the configured rate after the bucket drains."""
    limiter = RateLimiter(capacity=2, refill_per_second=10)
    # Drain the bucket.
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is False
    # Wait ~0.3s -> ~3 tokens refill, but capped at capacity=2.
    time.sleep(0.3)
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is False


def test_capacity_capped():
    """The bucket never exceeds capacity even after long idle."""
    limiter = RateLimiter(capacity=2, refill_per_second=100)
    time.sleep(0.2)  # Would add 20 tokens if uncapped.
    assert limiter.tokens <= 2.0 + 1e-9


def test_zero_capacity():
    """A zero-capacity bucket always denies."""
    limiter = RateLimiter(capacity=0, refill_per_second=10)
    assert limiter.allow() is False


def test_zero_refill():
    """A zero refill rate never adds tokens."""
    limiter = RateLimiter(capacity=1, refill_per_second=0)
    assert limiter.allow() is True
    assert limiter.allow() is False


def test_invalid_args():
    """Negative parameters raise ValueError."""
    try:
        RateLimiter(capacity=-1, refill_per_second=1)
        assert False, "expected ValueError for negative capacity"
    except ValueError:
        pass
    try:
        RateLimiter(capacity=1, refill_per_second=-1)
        assert False, "expected ValueError for negative refill"
    except ValueError:
        pass


def main():
    tests = [
        test_capacity_burst,
        test_refill_over_time,
        test_capacity_capped,
        test_zero_capacity,
        test_zero_refill,
        test_invalid_args,
    ]
    passed = 0
    for test in tests:
        test()
        passed += 1
        print(f"PASS: {test.__name__}")
    print(f"\nAll {passed} tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
