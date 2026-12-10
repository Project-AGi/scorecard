"""Tests for the token-bucket RateLimiter."""

import time
from rate_limiter import RateLimiter


def test_capacity_burst():
    # A bucket of capacity 3 allows exactly 3 immediate requests, then denies.
    rl = RateLimiter(capacity=3, refill_per_second=1)
    results = [rl.allow() for _ in range(5)]
    assert results == [True, True, True, False, False], results


def test_refill_over_time():
    # 10 tokens/sec: after draining, wait ~0.3s and expect ~3 tokens available.
    rl = RateLimiter(capacity=10, refill_per_second=10)
    for _ in range(10):
        assert rl.allow() is True
    assert rl.allow() is False
    time.sleep(0.35)
    # Should have refilled roughly 3-4 tokens.
    allowed = sum(1 for _ in range(10) if rl.allow())
    assert 2 <= allowed <= 5, allowed


def test_capacity_capped():
    # Tokens must never exceed capacity even after long idle.
    rl = RateLimiter(capacity=5, refill_per_second=100)
    time.sleep(0.2)
    allowed = sum(1 for _ in range(20) if rl.allow())
    assert allowed == 5, allowed


def test_zero_refill_never_refills():
    rl = RateLimiter(capacity=2, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is True
    time.sleep(0.1)
    assert rl.allow() is False


def test_invalid_params():
    try:
        RateLimiter(capacity=0, refill_per_second=1)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        RateLimiter(capacity=1, refill_per_second=-1)
        assert False, "expected ValueError"
    except ValueError:
        pass


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    passed = 0
    for t in tests:
        t()
        print(f"PASS: {t.__name__}")
        passed += 1
    print(f"\nAll {passed} tests passed.")
