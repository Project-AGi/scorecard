"""Tests for the token-bucket RateLimiter."""

import time
from rate_limiter import RateLimiter


def test_initial_burst_capacity():
    """A fresh limiter allows `capacity` rapid requests in a row."""
    rl = RateLimiter(capacity=3, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # bucket empty


def test_refill_over_time():
    """Tokens refill at the configured rate, allowing more requests."""
    # 2 tokens/sec, wait 1s => 2 tokens refilled.
    rl = RateLimiter(capacity=2, refill_per_second=2)
    # Drain the bucket.
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    # Wait for refill.
    time.sleep(1.0)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False


def test_capacity_capped_at_max():
    """Bucket never exceeds capacity even after long idle."""
    rl = RateLimiter(capacity=2, refill_per_second=10)
    time.sleep(0.5)  # would add 5 tokens if uncapped
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False


def test_zero_capacity_never_allows():
    """A bucket with zero capacity always denies."""
    rl = RateLimiter(capacity=0, refill_per_second=5)
    assert rl.allow() is False


def test_zero_refill_never_refills():
    """A bucket with zero refill rate never recovers after draining."""
    rl = RateLimiter(capacity=1, refill_per_second=0)
    assert rl.allow() is True
    time.sleep(0.5)
    assert rl.allow() is False


def test_average_rate_over_long_run():
    """Over a long run, throughput ~ capacity + refill_rate * duration."""
    rl = RateLimiter(capacity=10, refill_per_second=10)
    allowed = 0
    duration = 2.0
    start = time.monotonic()
    while time.monotonic() - start < duration:
        if rl.allow():
            allowed += 1
    # Expected: 10 initial + 10/sec * 2sec = ~30 (small tolerance).
    assert 27 <= allowed <= 31, f"expected ~30, got {allowed}"


if __name__ == "__main__":
    test_initial_burst_capacity()
    print("PASS: initial burst capacity")
    test_refill_over_time()
    print("PASS: refill over time")
    test_capacity_capped_at_max()
    print("PASS: capacity capped at max")
    test_zero_capacity_never_allows()
    print("PASS: zero capacity never allows")
    test_zero_refill_never_refills()
    print("PASS: zero refill never refills")
    test_average_rate_over_long_run()
    print("PASS: average rate over long run")
    print("\nAll tests passed.")
