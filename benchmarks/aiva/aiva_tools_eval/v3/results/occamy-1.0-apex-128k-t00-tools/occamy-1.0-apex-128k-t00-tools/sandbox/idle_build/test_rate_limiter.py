"""Tests for the token-bucket RateLimiter."""

import time
from rate_limiter import RateLimiter


def test_initial_tokens_allowed():
    rl = RateLimiter(capacity=3, refill_per_second=0)
    for _ in range(3):
        assert rl.allow() is True, "should allow while tokens remain"
    assert rl.allow() is False, "should deny when bucket is empty"


def test_refill_over_time():
    rl = RateLimiter(capacity=2, refill_per_second=10)
    # Drain the bucket
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # empty
    # Wait for refill (~0.2s -> ~2 tokens)
    time.sleep(0.25)
    assert rl.allow() is True, "should allow after refill"


def test_capacity_capped():
    rl = RateLimiter(capacity=2, refill_per_second=100)
    time.sleep(0.1)  # would add 10 tokens, but capped at 2
    count = 0
    while rl.allow():
        count += 1
    assert count == 2, f"capacity cap exceeded: {count}"


def test_zero_capacity():
    rl = RateLimiter(capacity=0, refill_per_second=1)
    assert rl.allow() is False, "zero capacity should always deny"


def test_burst_then_throttle():
    rl = RateLimiter(capacity=5, refill_per_second=1)
    bursts = sum(1 for _ in range(5) if rl.allow())
    assert bursts == 5, "burst should allow all capacity tokens"
    immediate = sum(1 for _ in range(5) if rl.allow())
    assert immediate == 0, "immediate follow-up should be throttled"


if __name__ == "__main__":
    test_initial_tokens_allowed()
    test_refill_over_time()
    test_capacity_capped()
    test_zero_capacity()
    test_burst_then_throttle()
    print("All RateLimiter tests passed.")
