"""Tests for the token-bucket RateLimiter (uses a fake clock, no sleeping)."""

from rate_limiter import RateLimiter


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def advance(self, seconds):
        self.t += seconds


def test_burst_up_to_capacity():
    clock = FakeClock()
    rl = RateLimiter(capacity=3, refill_per_second=1, _clock=clock)
    results = [rl.allow() for _ in range(3)]
    assert results == [True, True, True], results
    assert rl.allow() is False  # bucket empty


def test_refill_allows_after_wait():
    clock = FakeClock()
    rl = RateLimiter(capacity=2, refill_per_second=1, _clock=clock)
    assert rl.allow() and rl.allow()
    assert rl.allow() is False
    clock.advance(1.0)  # one token refills
    assert rl.allow() is True
    assert rl.allow() is False


def test_capacity_is_capped():
    clock = FakeClock()
    rl = RateLimiter(capacity=2, refill_per_second=10, _clock=clock)
    clock.advance(100)  # would refill 1000 tokens, but capped at 2
    assert [rl.allow() for _ in range(2)] == [True, True]
    assert rl.allow() is False


def test_partial_refill():
    clock = FakeClock()
    rl = RateLimiter(capacity=5, refill_per_second=2, _clock=clock)
    for _ in range(5):
        rl.allow()
    clock.advance(0.4)  # 0.8 tokens -> not enough for one
    assert rl.allow() is False
    clock.advance(0.1)  # total 1.0 tokens -> enough
    assert rl.allow() is True


def test_invalid_args():
    try:
        RateLimiter(capacity=0, refill_per_second=1)
        assert False
    except ValueError:
        pass
    try:
        RateLimiter(capacity=1, refill_per_second=0)
        assert False
    except ValueError:
        pass


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS {t.__name__}")
    print(f"{len(tests)} tests passed")
