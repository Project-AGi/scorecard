"""Tests for the token-bucket RateLimiter."""

import time
from rate_limiter import RateLimiter


def test_initial_tokens_allowed():
    """A fresh limiter with capacity N allows N rapid requests."""
    rl = RateLimiter(capacity=3, refill_per_second=0)
    results = [rl.allow() for _ in range(5)]
    assert results == [True, True, True, False, False], results


def test_refill_over_time():
    """Tokens refill at the configured rate, capping at capacity."""
    rl = RateLimiter(capacity=2, refill_per_second=10)
    # Drain the bucket.
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    # Wait for ~0.3s => ~3 tokens, but capped at capacity 2.
    time.sleep(0.3)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False


def test_capacity_is_cap():
    """Bucket never exceeds capacity even after long idle."""
    rl = RateLimiter(capacity=1, refill_per_second=100)
    time.sleep(0.2)  # would add 20 tokens without a cap
    assert rl.allow() is True
    assert rl.allow() is False


def test_zero_capacity():
    """A bucket with zero capacity always denies."""
    rl = RateLimiter(capacity=0, refill_per_second=5)
    assert rl.allow() is False


def test_burst_then_average():
    """Burst allowed up to capacity; sustained rate limited by refill."""
    rl = RateLimiter(capacity=5, refill_per_second=2)
    # Burst of 5.
    for _ in range(5):
        assert rl.allow() is True
    # 6th immediately denied.
    assert rl.allow() is False
    # After 1s, ~2 tokens refilled.
    time.sleep(1.0)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False


if __name__ == "__main__":
    test_initial_tokens_allowed()
    test_refill_over_time()
    test_capacity_is_cap()
    test_zero_capacity()
    test_burst_then_average()
    print("All RateLimiter tests passed.")
