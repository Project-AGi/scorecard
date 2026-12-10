"""Tests for the token-bucket rate limiter in rate_limiter.py."""

import time

from rate_limiter import RateLimiter


def test_initial_capacity_allows_burst():
    # capacity 3, no refill: first 3 requests allowed, then denied.
    rl = RateLimiter(capacity=3, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False


def test_bucket_refills_over_time():
    # capacity 5, refill 20/s. Drain it, wait ~0.3s -> ~6 tokens (capped at 5).
    rl = RateLimiter(capacity=5, refill_per_second=20)
    for _ in range(5):
        assert rl.allow() is True
    assert rl.allow() is False
    time.sleep(0.3)
    # ~6 tokens should have refilled (capped at 5), so several requests pass.
    allowed = sum(1 for _ in range(10) if rl.allow())
    assert allowed >= 4, f"expected refill to allow >=4, got {allowed}"


def test_bucket_never_exceeds_capacity():
    # capacity 2, fast refill: tokens should not grow past capacity.
    rl = RateLimiter(capacity=2, refill_per_second=1000)
    time.sleep(0.2)
    assert rl.tokens <= 2 + 1e-9, f"tokens exceeded capacity: {rl.tokens}"


def test_zero_capacity_always_denies():
    rl = RateLimiter(capacity=0, refill_per_second=5)
    assert rl.allow() is False


def test_invalid_arguments():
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


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    passed = 0
    for t in tests:
        t()
        passed += 1
        print(f"PASS: {t.__name__}")
    print(f"\nAll {passed} tests passed.")
