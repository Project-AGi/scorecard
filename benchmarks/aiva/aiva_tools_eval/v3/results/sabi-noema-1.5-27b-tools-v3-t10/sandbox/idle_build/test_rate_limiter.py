"""Tests for rate_limiter.RateLimiter (token-bucket algorithm).

Uses an injectable clock for deterministic behaviour, plus one real-time
test to prove it works with the wall clock.
"""

import time

from rate_limiter import RateLimiter


class FakeClock:
    """Controllable monotonic clock for deterministic tests."""

    def __init__(self, start: float = 1000.0):
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def fresh(capacity=5, rate=1.0, clock=None):
    # Default to the real monotonic clock when no fake clock is supplied.
    return RateLimiter(capacity, rate, clock=clock if clock is not None else time.monotonic)


def test_burst_is_capped_at_capacity():
    clock = FakeClock()
    rl = fresh(capacity=5, rate=1.0, clock=clock)
    # All 5 tokens should be available instantly (bucket starts full).
    assert all(rl.allow() for _ in range(5))
    # 6th request must be denied: bucket is empty.
    assert rl.allow() is False
    print("PASS: burst capped at capacity (5 allowed, 1 denied)")


def test_refill_over_time():
    clock = FakeClock()
    rl = fresh(capacity=5, rate=2.0, clock=clock)
    assert all(rl.allow() for _ in range(5))
    assert rl.allow() is False, "bucket should be empty after the burst"
    clock.advance(0.5)  # at 2 tokens/sec -> 1 token refilled after 0.5 s
    assert rl.allow() is True, "one token should have been refilled"
    assert rl.allow() is False, "bucket should be empty again"
    print("PASS: tokens refill over time (rate-aware)")


def test_bucket_is_caps_at_capacity():
    clock = FakeClock()
    rl = fresh(capacity=3, rate=10.0, clock=clock)
    clock.advance(100.0)  # way more than capacity of refill available
    # Only capacity tokens may be used, never more.
    assert sum(rl.allow() for _ in range(3)) == 3
    assert rl.allow() is False
    print("PASS: bucket never exceeds capacity")


def test_no_refill_when_rate_is_zero():
    clock = FakeClock()
    rl = fresh(capacity=2, rate=0.0, clock=clock)
    assert rl.allow() and rl.allow()
    clock.advance(50.0)
    assert rl.allow() is False, "no refill allowed with zero rate"
    print("PASS: zero refill rate keeps the bucket dry")


def test_invalid_params_raise():
    try:
        fresh(capacity=-1, rate=1.0)
        raise AssertionError("negative capacity accepted")
    except ValueError:
        pass
    try:
        fresh(capacity=1, rate=-1.0)
        raise AssertionError("negative refill rate accepted")
    except ValueError:
        pass
    print("PASS: invalid parameters are rejected")


def test_real_wall_clock():
    # Proves the limiter behaves with the real, monotonic clock.
    rl = fresh(capacity=1, rate=2.0)  # 2 tokens/sec, bucket holds 1
    assert rl.allow() is True
    assert rl.allow() is False
    time.sleep(0.55)  # > 1/2 s, so at least one token should be back
    assert rl.allow() is True, "wall-clock refill failed"
    print("PASS: refill works against the real wall clock")


def main() -> None:
    tests = [
        test_burst_is_capped_at_capacity,
        test_refill_over_time,
        test_bucket_is_caps_at_capacity,
        test_no_refill_when_rate_is_zero,
        test_invalid_params_raise,
        test_real_wall_clock,
    ]
    failures = 0
    for test in tests:
        try:
            test()
        except AssertionError as exc:
            failures += 1
            print(f"FAIL: {test.__name__}: {exc}")
    print("\n" + ("ALL TESTS PASSED" if failures == 0 else f"{failures} TEST(S) FAILED"))
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
