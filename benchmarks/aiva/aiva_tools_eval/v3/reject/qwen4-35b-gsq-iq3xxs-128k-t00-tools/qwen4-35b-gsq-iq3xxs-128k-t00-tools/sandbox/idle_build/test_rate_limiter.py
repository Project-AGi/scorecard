"""Tests for RateLimiter using a fake clock (no sleeping needed)."""

from rate_limiter import RateLimiter


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def advance(self, dt):
        self.t += dt


def test_burst_within_capacity():
    clock = FakeClock()
    rl = RateLimiter(capacity=3, refill_per_second=1, _clock=clock)
    results = [rl.allow() for _ in range(3)]
    assert results == [True, True, True], results
    assert rl.allow() is False  # bucket empty
    print("PASS: burst of 3 allowed, 4th denied")


def test_refill_allows_new_request():
    clock = FakeClock()
    rl = RateLimiter(capacity=3, refill_per_second=1, _clock=clock)
    for _ in range(3):
        rl.allow()
    assert rl.allow() is False
    clock.advance(2.0)  # 2 tokens refilled
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # only 2 tokens were available
    print("PASS: refill of 2 tokens allows exactly 2 requests")


def test_capacity_caps_refill():
    clock = FakeClock()
    rl = RateLimiter(capacity=2, refill_per_second=10, _clock=clock)
    clock.advance(100)  # would refill 1000 tokens, capped at 2
    assert [rl.allow() for _ in range(2)] == [True, True]
    assert rl.allow() is False
    print("PASS: bucket never exceeds capacity")


def test_invalid_args():
    for kwargs in ({"capacity": 0, "refill_per_second": 1},
                   {"capacity": 1, "refill_per_second": 0}):
        try:
            RateLimiter(**kwargs)
            raise AssertionError(f"expected ValueError for {kwargs}")
        except ValueError:
            pass
    print("PASS: invalid arguments raise ValueError")


if __name__ == "__main__":
    test_burst_within_capacity()
    test_refill_allows_new_request()
    test_capacity_caps_refill()
    test_invalid_args()
    print("All tests passed.")