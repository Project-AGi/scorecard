"""Tests for the token-bucket RateLimiter.

Uses a fake clock so refill behaviour is deterministic without sleeping.
"""

from rate_limiter import RateLimiter


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def test_burst_then_empty():
    clock = FakeClock()
    limiter = RateLimiter(capacity=3, refill_per_second=1.0, time_func=clock)
    assert [limiter.allow() for _ in range(3)] == [True, True, True], "initial burst of 3 should pass"
    assert limiter.allow() is False, "4th request with empty bucket should be denied"


def test_refill():
    clock = FakeClock()
    limiter = RateLimiter(capacity=3, refill_per_second=1.0, time_func=clock)
    for _ in range(3):
        assert limiter.allow() is True
    assert limiter.allow() is False
    clock.advance(1.0)  # one token refills
    assert limiter.allow() is True, "one refilled token should allow one request"
    assert limiter.allow() is False, "bucket should be empty again"


def test_refill_capped_at_capacity():
    clock = FakeClock()
    limiter = RateLimiter(capacity=2, refill_per_second=10.0, time_func=clock)
    assert limiter.allow() is True
    assert limiter.allow() is True
    clock.advance(100.0)  # far more than capacity worth of refill
    assert [limiter.allow() for _ in range(2)] == [True, True]
    assert limiter.allow() is False, "bucket must not exceed capacity"


def test_fractional_refill():
    clock = FakeClock()
    limiter = RateLimiter(capacity=1, refill_per_second=2.0, time_func=clock)
    assert limiter.allow() is True
    assert limiter.allow() is False
    clock.advance(0.4)  # 0.8 tokens -- not enough yet
    assert limiter.allow() is False
    clock.advance(0.1)  # 1.0 token total
    assert limiter.allow() is True


def test_real_clock_smoke():
    limiter = RateLimiter(capacity=1, refill_per_second=0.0)
    assert limiter.allow() is True
    assert limiter.allow() is False


if __name__ == "__main__":
    test_burst_then_empty()
    test_refill()
    test_refill_capped_at_capacity()
    test_fractional_refill()
    test_real_clock_smoke()
    print("All rate limiter tests passed.")
