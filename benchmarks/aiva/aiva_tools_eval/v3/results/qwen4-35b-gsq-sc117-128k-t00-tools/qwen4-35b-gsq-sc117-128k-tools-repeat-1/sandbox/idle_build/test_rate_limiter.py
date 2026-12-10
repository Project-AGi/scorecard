"""Tests for the token-bucket RateLimiter using a fake clock (no sleeping)."""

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


def test_refill_allows_after_wait():
    clock = FakeClock()
    rl = RateLimiter(capacity=3, refill_per_second=1, _clock=clock)
    for _ in range(3):
        assert rl.allow()
    assert rl.allow() is False
    clock.advance(1.0)  # one token refills
    assert rl.allow() is True
    assert rl.allow() is False


def test_capacity_is_capped():
    clock = FakeClock()
    rl = RateLimiter(capacity=2, refill_per_second=10, _clock=clock)
    clock.advance(100)  # would refill 1000 tokens, but capped at 2
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False


def test_average_rate_enforced():
    clock = FakeClock()
    rl = RateLimiter(capacity=5, refill_per_second=2, _clock=clock)
    allowed = 0
    for _ in range(20):  # 20 requests over 10 seconds
        if rl.allow():
            allowed += 1
        clock.advance(0.5)
    # 5 initial + ~2/s * 10s = ~25 possible, but only 20 requests -> most allowed
    assert allowed >= 15, allowed


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS: {t.__name__}")
    print(f"All {len(tests)} tests passed.")