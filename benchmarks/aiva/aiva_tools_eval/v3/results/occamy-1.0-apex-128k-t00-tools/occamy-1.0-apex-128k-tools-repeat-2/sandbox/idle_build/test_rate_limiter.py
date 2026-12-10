"""Tests for the token-bucket RateLimiter."""

import time
from rate_limiter import RateLimiter


def test_basic_allow_and_deny():
    # capacity 2: first two requests allowed, third denied (no refill yet)
    rl = RateLimiter(capacity=2, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    # bucket stays empty
    assert rl.allow() is False
    print("PASS: basic allow/deny with zero refill")


def test_refill_over_time():
    # 1 token capacity, 10 tokens/sec. After draining, wait and recover.
    rl = RateLimiter(capacity=1, refill_per_second=10)
    assert rl.allow() is True
    assert rl.allow() is False  # bucket empty
    time.sleep(0.25)  # ~2.5 tokens refill, capped at 1
    assert rl.allow() is True
    print("PASS: bucket refills over time")


def test_capacity_cap():
    # Even after long wait, bucket never exceeds capacity.
    rl = RateLimiter(capacity=3, refill_per_second=100)
    time.sleep(0.1)
    for _ in range(3):
        assert rl.allow() is True
    assert rl.allow() is False
    print("PASS: bucket capped at capacity")


def test_burst_then_sustain():
    # capacity 5, 1/sec. Burst of 5, then 1 per second.
    rl = RateLimiter(capacity=5, refill_per_second=1)
    for _ in range(5):
        assert rl.allow() is True
    assert rl.allow() is False
    time.sleep(1.05)
    assert rl.allow() is True
    assert rl.allow() is False  # only ~1 token refilled
    print("PASS: burst then sustained rate")


def test_zero_capacity():
    rl = RateLimiter(capacity=0, refill_per_second=1)
    assert rl.allow() is False
    print("PASS: zero capacity always denies")


def test_invalid_args():
    try:
        RateLimiter(capacity=-1, refill_per_second=1)
        assert False, "should have raised"
    except ValueError:
        pass
    try:
        RateLimiter(capacity=1, refill_per_second=-1)
        assert False, "should have raised"
    except ValueError:
        pass
    print("PASS: invalid arguments rejected")


if __name__ == "__main__":
    test_basic_allow_and_deny()
    test_refill_over_time()
    test_capacity_cap()
    test_burst_then_sustain()
    test_zero_capacity()
    test_invalid_args()
    print("\nAll tests passed.")
