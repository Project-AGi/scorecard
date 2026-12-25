"""Tests for the token-bucket RateLimiter."""

import time

from rate_limiter import RateLimiter


def test_burst_limited_to_capacity():
    rl = RateLimiter(capacity=3, refill_per_second=100)
    results = [rl.allow() for _ in range(5)]
    assert results == [True, True, True, False, False], results
    print("PASS: burst limited to capacity (3 allowed, 2 denied)")


def test_refill_allows_requests_again():
    rl = RateLimiter(capacity=1, refill_per_second=10)
    assert rl.allow() is True
    assert rl.allow() is False  # bucket empty
    time.sleep(0.15)  # ~1.5 tokens refilled
    assert rl.allow() is True  # one token available again
    print("PASS: refill allows requests again after a pause")


def test_bucket_capped_at_capacity():
    rl = RateLimiter(capacity=2, refill_per_second=1000)
    time.sleep(0.2)  # would refill 200 tokens, capped at 2
    results = [rl.allow() for _ in range(4)]
    assert results == [True, True, False, False], results
    print("PASS: bucket capped at capacity")


if __name__ == "__main__":
    test_burst_limited_to_capacity()
    test_refill_allows_requests_again()
    test_bucket_capped_at_capacity()
    print("All tests passed.")
