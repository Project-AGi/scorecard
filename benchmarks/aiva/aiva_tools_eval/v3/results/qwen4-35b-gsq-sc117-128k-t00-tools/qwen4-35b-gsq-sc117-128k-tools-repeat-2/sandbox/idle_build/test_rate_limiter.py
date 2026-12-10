"""Tests for the token-bucket RateLimiter using a fake clock (no sleeping)."""

from rate_limiter import RateLimiter


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def advance(self, seconds):
        self.t += seconds


def test_burst_within_capacity():
    clock = FakeClock()
    rl = RateLimiter(capacity=3, refill_per_second=1, _clock=clock)
    results = [rl.allow() for _ in range(3)]
    assert results == [True, True, True], results
    assert rl.allow() is False  # bucket empty


def test_refill_allows_new_request():
    clock = FakeClock()
    rl = RateLimiter(capacity=3, refill_per_second=1, _clock=clock)
    for _ in range(3):
        rl.allow()
    assert rl.allow() is False
    clock.advance(2.0)  # refills 2 tokens
    assert [rl.allow(), rl.allow()] == [True, True]
    assert rl.allow() is False


def test_capacity_is_a_ceiling():
    clock = FakeClock()
    rl = RateLimiter(capacity=2, refill_per_second=10, _clock=clock)
    clock.advance(100)  # would refill 1000 tokens, but capped at 2
    assert [rl.allow(), rl.allow()] == [True, True]
    assert rl.allow() is False


def test_average_rate_enforced():
    clock = FakeClock()
    rl = RateLimiter(capacity=1, refill_per_second=1, _clock=clock)
    allowed = 0
    for _ in range(10):
        if rl.allow():
            allowed += 1
        clock.advance(1.0)  # one token refilled per second
    assert allowed == 10, allowed  # exactly one per second over 10 seconds


def test_invalid_args():
    for kwargs in ({"capacity": 0, "refill_per_second": 1},
                   {"capacity": 1, "refill_per_second": 0}):
        try:
            RateLimiter(**kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {kwargs}")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS: {t.__name__}")
    print(f"\nAll {len(tests)} tests passed.")