"""Tests for the token-bucket RateLimiter in rate_limiter.py.

Uses a fake clock so the tests are deterministic and instant.
Run with: python3 test_rate_limiter.py
"""

import sys

from rate_limiter import RateLimiter


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def test_burst_up_to_capacity():
    clock = FakeClock()
    rl = RateLimiter(capacity=3, refill_per_second=1, clock=clock)
    results = [rl.allow() for _ in range(3)]
    assert results == [True, True, True], results
    print("PASS: burst of 3 allowed when capacity=3")


def test_denied_when_empty():
    clock = FakeClock()
    rl = RateLimiter(capacity=3, refill_per_second=1, clock=clock)
    for _ in range(3):
        rl.allow()
    assert rl.allow() is False, "4th request should be denied (bucket empty)"
    print("PASS: 4th request denied when bucket empty")


def test_refill_over_time():
    clock = FakeClock()
    rl = RateLimiter(capacity=2, refill_per_second=2, clock=clock)
    assert rl.allow() and rl.allow()
    assert not rl.allow()  # empty
    clock.advance(0.5)  # 0.5s * 2/s = 1 token refilled
    assert rl.allow() is True, "should be allowed after refill"
    assert not rl.allow(), "bucket empty again"
    print("PASS: refill adds tokens over time (2/s -> 1 token in 0.5s)")


def test_capacity_cap():
    clock = FakeClock()
    rl = RateLimiter(capacity=2, refill_per_second=10, clock=clock)
    clock.advance(100)  # would refill 1000 tokens, but capped at 2
    assert rl.tokens == 2, rl.tokens
    assert rl.allow() and rl.allow()
    assert not rl.allow()
    print("PASS: tokens capped at capacity")


def test_average_rate_enforced():
    # Over 10 seconds at 1 token/s, exactly 10 requests should be allowed
    # (plus the initial burst of capacity=1).
    clock = FakeClock()
    rl = RateLimiter(capacity=1, refill_per_second=1, clock=clock)
    allowed = 0
    for i in range(100):  # 100 attempts, one every 0.1s over 10s
        if rl.allow():
            allowed += 1
        clock.advance(0.1)
    # 1 initial token + 9 refilled tokens (t=1s..9s) = 10 allowed
    assert allowed == 10, allowed
    print("PASS: average rate enforced (10 allowed over 9.9s at 1/s + burst 1)")


def test_invalid_args():
    for kwargs in ({"capacity": 0, "refill_per_second": 1},
                   {"capacity": 1, "refill_per_second": 0}):
        try:
            RateLimiter(**kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {kwargs}")
    print("PASS: invalid arguments raise ValueError")


if __name__ == "__main__":
    test_burst_up_to_capacity()
    test_denied_when_empty()
    test_refill_over_time()
    test_capacity_cap()
    test_average_rate_enforced()
    test_invalid_args()
    print("\nAll tests passed.")
    sys.exit(0)