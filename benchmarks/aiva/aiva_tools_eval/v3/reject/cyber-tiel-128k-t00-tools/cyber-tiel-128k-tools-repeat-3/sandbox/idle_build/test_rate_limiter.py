"""Tests for the token-bucket RateLimiter."""

import time
from rate_limiter import RateLimiter


def test_capacity_burst():
    # A fresh limiter with capacity 3 allows exactly 3 immediate requests.
    rl = RateLimiter(capacity=3, refill_per_second=1)
    results = [rl.allow() for _ in range(3)]
    assert results == [True, True, True], results
    # The 4th immediate request must be denied (bucket empty).
    assert rl.allow() is False


def test_empty_bucket_denies():
    rl = RateLimiter(capacity=1, refill_per_second=100)
    assert rl.allow() is True
    assert rl.allow() is False


def test_refill_over_time():
    # Refill rate 100/s: after ~0.1s a token should be available again.
    rl = RateLimiter(capacity=1, refill_per_second=100)
    assert rl.allow() is True
    assert rl.allow() is False
    time.sleep(0.15)
    assert rl.allow() is True


def test_refill_capped_at_capacity():
    # Even after a long idle, the bucket cannot exceed capacity.
    rl = RateLimiter(capacity=2, refill_per_second=10)
    time.sleep(0.5)  # would add 5 tokens, but cap is 2
    assert rl.tokens <= 2.0 + 1e-9
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False


def test_average_rate_enforced():
    # 10 tokens/s: 5 requests should be allowed, then denied, then refill.
    rl = RateLimiter(capacity=5, refill_per_second=10)
    allowed = sum(1 for _ in range(5) if rl.allow())
    assert allowed == 5
    assert rl.allow() is False
    time.sleep(0.6)  # ~6 tokens refill, capped at 5
    assert sum(1 for _ in range(5) if rl.allow()) == 5


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    passed = 0
    for t in tests:
        t()
        passed += 1
        print(f"PASS: {t.__name__}")
    print(f"\nAll {passed} tests passed.")
