"""Tests for the token-bucket RateLimiter."""

import time
from rate_limiter import RateLimiter


def test_initial_capacity_allows_requests():
    rl = RateLimiter(capacity=3, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # bucket empty
    print("PASS: initial capacity of 3 allows exactly 3 requests")


def test_refill_over_time():
    rl = RateLimiter(capacity=2, refill_per_second=10)
    # Drain the bucket
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    # Wait for ~0.2s => ~2 tokens refill
    time.sleep(0.25)
    assert rl.allow() is True
    assert rl.allow() is True
    print("PASS: tokens refill over time and allow further requests")


def test_capacity_capped_at_maximum():
    rl = RateLimiter(capacity=2, refill_per_second=100)
    time.sleep(0.1)  # could add up to 10 tokens, but cap is 2
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # still capped at 2
    print("PASS: bucket is capped at capacity, excess refill discarded")


def test_zero_capacity_never_allows():
    rl = RateLimiter(capacity=0, refill_per_second=0)
    assert rl.allow() is False
    print("PASS: zero capacity never allows a request")


def test_reset():
    rl = RateLimiter(capacity=1, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is False
    rl.reset()
    assert rl.allow() is True
    print("PASS: reset restores bucket to full capacity")


def test_burst_then_throttle():
    rl = RateLimiter(capacity=5, refill_per_second=2)
    # Burst: consume all 5 tokens
    results = [rl.allow() for _ in range(7)]
    assert results == [True, True, True, True, True, False, False]
    # Wait for 1 token (0.5s)
    time.sleep(0.55)
    assert rl.allow() is True
    print("PASS: burst allowed up to capacity, then throttled; refills sustain rate")


if __name__ == "__main__":
    test_initial_capacity_allows_requests()
    test_refill_over_time()
    test_capacity_capped_at_maximum()
    test_zero_capacity_never_allows()
    test_reset()
    test_burst_then_throttle()
    print("\nAll tests passed!")
