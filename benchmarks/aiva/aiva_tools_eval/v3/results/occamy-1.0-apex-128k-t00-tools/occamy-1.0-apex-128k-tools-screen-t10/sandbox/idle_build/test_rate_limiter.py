"""Tests for the token-bucket RateLimiter."""

import time
from rate_limiter import RateLimiter


def test_initial_tokens():
    rl = RateLimiter(capacity=5, refill_per_second=1)
    assert rl.tokens == 5.0


def test_allow_until_empty():
    """Allow exactly `capacity` requests, then get denied."""
    rl = RateLimiter(capacity=3, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False


def test_capacity_capped():
    """Bucket must never exceed capacity."""
    rl = RateLimiter(capacity=3, refill_per_second=100)
    time.sleep(0.05)  # would add 5 tokens at 100/s
    assert rl.tokens <= 3.0


def test_refill_over_time():
    """Tokens refill at the expected rate."""
    rl = RateLimiter(capacity=10, refill_per_second=20)
    # Drain the bucket
    for _ in range(10):
        rl.allow()
    assert rl.allow() is False
    # Wait ~0.5s => should add ~10 tokens
    time.sleep(0.5)
    assert rl.allow() is True


def test_zero_capacity():
    rl = RateLimiter(capacity=0, refill_per_second=1)
    assert rl.allow() is False


def test_zero_refill():
    rl = RateLimiter(capacity=2, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # never refills


def test_burst_then_throttling():
    """Burst capacity, then enforce sustained rate."""
    rl = RateLimiter(capacity=2, refill_per_second=2)
    # Burst
    assert rl.allow() is True
    assert rl.allow() is True
    # Bucket empty, denied
    assert rl.allow() is False
    # After 0.5s, ~1 token refill
    time.sleep(0.5)
    assert rl.allow() is True


def test_invalid_arguments():
    for cap in [-1, -5]:
        for refill in [-1, -5]:
            try:
                RateLimiter(capacity=cap, refill_per_second=refill)
            except ValueError:
                pass
            else:
                raise AssertionError(f"Should reject capacity={cap}, refill={refill}")


if __name__ == "__main__":
    import traceback
    tests = [
        test_initial_tokens,
        test_allow_until_empty,
        test_capacity_capped,
        test_refill_over_time,
        test_zero_capacity,
        test_zero_refill,
        test_burst_then_throttling,
        test_invalid_arguments,
    ]
    passed = 0
    failed = 0
    for t in tests:
        try:
            t()
        except Exception:
            failed += 1
            print(f"FAIL: {t.__name__}")
            traceback.print_exc()
        else:
            passed += 1
            print(f"PASS: {t.__name__}")
    print(f"\n{passed} passed, {failed} failed, {len(tests)} total")
    if failed:
        exit(1)
