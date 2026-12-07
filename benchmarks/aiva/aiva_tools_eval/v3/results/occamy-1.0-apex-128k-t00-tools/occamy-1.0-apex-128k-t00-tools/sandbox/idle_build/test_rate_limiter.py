"""Tests for the token-bucket RateLimiter."""

import time
from rate_limiter import RateLimiter


def test_initial_capacity_allows_burst():
    """A fresh limiter with capacity N allows N rapid requests."""
    rl = RateLimiter(capacity=3, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # bucket empty


def test_refill_over_time_allows_more():
    """Tokens refill at the configured rate, allowing more requests."""
    rl = RateLimiter(capacity=2, refill_per_second=10)
    # Drain the bucket.
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    # Wait for ~1 token to refill.
    time.sleep(0.15)  # 10 tokens/s * 0.15s = 1.5 tokens
    assert rl.allow() is True


def test_capacity_capped_at_max():
    """Bucket never exceeds the configured capacity."""
    rl = RateLimiter(capacity=2, refill_per_second=100)
    time.sleep(0.1)  # would add 10 tokens, but capped at 2
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False


def test_zero_capacity_never_allows():
    """A bucket with zero capacity always denies requests."""
    rl = RateLimiter(capacity=0, refill_per_second=1)
    assert rl.allow() is False


def test_zero_refill_never_refills():
    """A limiter with zero refill rate never regains tokens."""
    rl = RateLimiter(capacity=1, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is False
    time.sleep(0.2)
    assert rl.allow() is False


def test_average_rate_over_long_run():
    """Over a long period, throughput approaches refill rate."""
    rl = RateLimiter(capacity=10, refill_per_second=20)
    count = 0
    start = time.monotonic()
    while time.monotonic() - start < 1.0:
        if rl.allow():
            count += 1
    # Allow some tolerance: at least the capacity burst + ~18 from refill.
    assert count >= 18
    # But not more than capacity + full second of refill.
    assert count <= 30


if __name__ == "__main__":
    test_initial_capacity_allows_burst()
    test_refill_over_time_allows_more()
    test_capacity_capped_at_max()
    test_zero_capacity_never_allows()
    test_zero_refill_never_refills()
    test_average_rate_over_long_run()
    print("All RateLimiter tests passed.")
