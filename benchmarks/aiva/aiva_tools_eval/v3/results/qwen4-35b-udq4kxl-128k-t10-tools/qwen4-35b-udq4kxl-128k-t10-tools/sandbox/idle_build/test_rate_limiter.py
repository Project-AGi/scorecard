"""Tests for the token-bucket RateLimiter in rate_limiter.py.

Run with: python test_rate_limiter.py
Uses an injected fake clock for deterministic assertions, plus one
real-time integration test.
"""

import sys
import time

from rate_limiter import RateLimiter


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def test_burst_capacity():
    clock = FakeClock()
    rl = RateLimiter(capacity=3, refill_per_second=1, _clock=clock)
    assert [rl.allow() for _ in range(3)] == [True, True, True], \
        "first `capacity` requests with a full bucket should all be allowed"
    assert rl.allow() is False, "4th request with an empty bucket should be denied"
    print("PASS test_burst_capacity: 3/3 allowed, 4th denied when bucket empty")


def test_refill():
    clock = FakeClock()
    rl = RateLimiter(capacity=2, refill_per_second=1, _clock=clock)
    assert rl.allow() and rl.allow()
    assert rl.allow() is False, "bucket should be empty"
    clock.advance(1.0)  # refill 1 token at 1/sec
    assert rl.allow() is True, "should allow after one token refilled"
    assert rl.allow() is False, "refill should have produced exactly 1 token"
    print("PASS test_refill: denied when empty, allowed after 1s refill")


def test_bucket_caps_at_capacity():
    clock = FakeClock()
    rl = RateLimiter(capacity=2, refill_per_second=10, _clock=clock)
    clock.advance(1000.0)  # would add 10,000 tokens — but capacity caps at 2
    assert [rl.allow() for _ in range(2)] == [True, True]
    assert rl.allow() is False, "bucket must never exceed capacity"
    print("PASS test_bucket_caps_at_capacity: bucket capped at capacity after long idle")


def test_average_rate_real_time():
    """Real-time test: capacity 2, refill 5/s. Drain burst, then sample a
    2-second window — should allow roughly 2 (burst) + ~10 (refill) ≈ 12 max,
    while a requester with no waiting never exceeds the average rate."""
    rl = RateLimiter(capacity=2, refill_per_second=5)
    # Drain the burst.
    while rl.allow():
        pass
    allowed = 0
    end = time.monotonic() + 1.0
    while time.monotonic() < end:
        if rl.allow():
            allowed += 1
        time.sleep(0.01)
    assert 0 <= allowed <= 8, f"unexpected allow count {allowed} in 1s at 5/s refill"
    assert allowed >= 3, f"refill too slow: only {allowed} allowed in 1s"
    print(f"PASS test_average_rate_real_time: {allowed} allowed during 1s "
          f"window at capacity=2, refill=5/s")


def test_rejects_bad_args():
    try:
        RateLimiter(capacity=0, refill_per_second=1)
        raise AssertionError("capacity=0 should raise ValueError")
    except ValueError:
        pass
    try:
        RateLimiter(capacity=1, refill_per_second=0)
        raise AssertionError("refill=0 should raise ValueError")
    except ValueError:
        pass
    print("PASS test_rejects_bad_args: ValueError on capacity<1 or refill<=0")


if __name__ == "__main__":
    test_burst_capacity()
    test_refill()
    test_bucket_caps_at_capacity()
    test_average_rate_real_time()
    test_rejects_bad_args()
    print("\nAll tests passed ✔")
    sys.exit(0)
