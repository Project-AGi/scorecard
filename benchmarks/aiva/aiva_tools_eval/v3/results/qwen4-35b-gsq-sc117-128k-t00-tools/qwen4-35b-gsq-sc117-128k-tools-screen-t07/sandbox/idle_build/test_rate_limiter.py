"""Tests for the token-bucket RateLimiter using a fake clock (deterministic)."""

from rate_limiter import RateLimiter


class FakeClock:
    def __init__(self, t=0.0):
        self.t = t

    def __call__(self):
        return self.t

    def advance(self, seconds):
        self.t += seconds


def test_burst_up_to_capacity():
    clock = FakeClock()
    rl = RateLimiter(capacity=3, refill_per_second=1.0, _clock=clock)
    results = [rl.allow() for _ in range(3)]
    assert results == [True, True, True], results
    assert rl.allow() is False  # bucket empty, no time passed
    print("PASS: burst allows exactly 'capacity' requests, then denies")


def test_refill_restores_tokens():
    clock = FakeClock()
    rl = RateLimiter(capacity=2, refill_per_second=2.0, _clock=clock)
    assert rl.allow() and rl.allow()          # drain
    assert not rl.allow()
    clock.advance(0.5)                        # 0.5s * 2/s = 1 token
    assert rl.allow() is True
    assert rl.allow() is False
    print("PASS: tokens refill proportionally to elapsed time")


def test_refill_capped_at_capacity():
    clock = FakeClock()
    rl = RateLimiter(capacity=2, refill_per_second=10.0, _clock=clock)
    clock.advance(100)                        # would add 1000 tokens
    assert rl.allow() and rl.allow()
    assert not rl.allow()                     # capped at capacity=2
    print("PASS: bucket never exceeds capacity")


def test_sustained_rate_limit():
    clock = FakeClock()
    rl = RateLimiter(capacity=1, refill_per_second=1.0, _clock=clock)
    allowed = 0
    for _ in range(10):                       # 10 requests, 1s apart
        if rl.allow():
            allowed += 1
        clock.advance(1.0)
    assert allowed == 10, allowed             # 1 initial + 9 refills
    print("PASS: sustained rate of 1/s over 10 requests -> 10 allowed")


def test_validation():
    for bad in [(0, 1.0), (5, 0)]:
        try:
            RateLimiter(capacity=bad[0], refill_per_second=bad[1])
            raise AssertionError(f"expected ValueError for {bad}")
        except ValueError:
            pass
    print("PASS: invalid capacity/refill raise ValueError")


if __name__ == "__main__":
    test_burst_up_to_capacity()
    test_refill_restores_tokens()
    test_refill_capped_at_capacity()
    test_sustained_rate_limit()
    test_validation()
    print("\nALL TESTS PASSED")