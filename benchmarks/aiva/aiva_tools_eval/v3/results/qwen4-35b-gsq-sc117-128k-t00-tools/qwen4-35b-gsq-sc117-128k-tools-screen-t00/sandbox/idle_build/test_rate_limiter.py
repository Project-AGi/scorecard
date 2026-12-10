"""Tests for the token-bucket RateLimiter."""

import time

from rate_limiter import RateLimiter


def test_burst_within_capacity():
    limiter = RateLimiter(capacity=5, refill_per_second=1)
    results = [limiter.allow() for _ in range(5)]
    assert results == [True] * 5, "first `capacity` requests should be allowed"


def test_denial_when_empty():
    limiter = RateLimiter(capacity=3, refill_per_second=1)
    results = [limiter.allow() for _ in range(6)]
    assert results == [True, True, True, False, False, False], results


def test_refill_over_time():
    limiter = RateLimiter(capacity=2, refill_per_second=10)
    assert [limiter.allow() for _ in range(2)] == [True, True]
    assert limiter.allow() is False  # empty
    time.sleep(0.25)  # ~2.5 tokens refilled at 10/s
    assert limiter.allow() is True, "should allow after refill"


def test_capacity_is_a_ceiling():
    limiter = RateLimiter(capacity=2, refill_per_second=100)
    time.sleep(0.5)  # would refill 50 tokens, but capped at 2
    results = [limiter.allow() for _ in range(3)]
    assert results == [True, True, False], results


def test_invalid_args():
    for bad in [(0, 1), (5, 0), (-1, 1)]:
        try:
            RateLimiter(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {bad}")


if __name__ == "__main__":
    tests = [
        test_burst_within_capacity,
        test_denial_when_empty,
        test_refill_over_time,
        test_capacity_is_a_ceiling,
        test_invalid_args,
    ]
    failures = 0
    for t in tests:
        try:
            t()
            print(f"PASS: {t.__name__}")
        except AssertionError as e:
            failures += 1
            print(f"FAIL: {t.__name__}: {e}")
    print(f"\n{len(tests) - failures}/{len(tests)} tests passed")
    raise SystemExit(0 if failures == 0 else 1)