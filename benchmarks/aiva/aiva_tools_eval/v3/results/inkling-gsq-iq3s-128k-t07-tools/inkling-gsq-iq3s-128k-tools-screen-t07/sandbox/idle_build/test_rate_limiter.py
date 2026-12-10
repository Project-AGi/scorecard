"""Tests for the token-bucket rate limiter.

Run with: python3 test_rate_limiter.py
Uses an injectable fake clock so tests are deterministic and fast.
"""

from rate_limiter import RateLimiter


class FakeClock:
    def __init__(self, start=0.0):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def test_burst_allowed_up_to_capacity():
    clock = FakeClock()
    limiter = RateLimiter(capacity=5, refill_per_second=1.0, clock=clock)
    results = [limiter.allow() for _ in range(5)]
    assert results == [True] * 5, results
    assert limiter.allow() is False, "6th request should be denied"
    print("PASS: burst allowed up to capacity, then denied")


def test_refill_over_time():
    clock = FakeClock()
    limiter = RateLimiter(capacity=5, refill_per_second=2.0, clock=clock)
    assert [limiter.allow() for _ in range(5)] == [True] * 5
    assert limiter.allow() is False
    clock.advance(0.5)  # 0.5s * 2 tokens/s = 1 token
    assert limiter.allow() is True
    assert limiter.allow() is False
    clock.advance(1.0)  # 1s * 2 tokens/s = 2 tokens
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is False
    print("PASS: tokens refill at the configured rate over time")


def test_bucket_capped_at_capacity():
    clock = FakeClock()
    limiter = RateLimiter(capacity=3, refill_per_second=10.0, clock=clock)
    clock.advance(10.0)  # plenty of time to refill
    assert limiter.tokens_available() == 3.0, limiter.tokens_available()
    print("PASS: bucket never exceeds capacity")


def test_no_refill_when_zero_rate():
    clock = FakeClock()
    limiter = RateLimiter(capacity=2, refill_per_second=0.0, clock=clock)
    assert limiter.allow() is True
    assert limiter.allow() is True
    clock.advance(100.0)
    assert limiter.allow() is False
    print("PASS: zero refill rate means no tokens ever return")


def test_time_until_next_token():
    clock = FakeClock()
    limiter = RateLimiter(capacity=1, refill_per_second=2.0, clock=clock)
    assert limiter.allow() is True
    assert limiter.allow() is False
    wait = limiter.time_until_next_token()
    assert abs(wait - 0.5) < 1e-9, wait
    clock.advance(0.5)
    assert limiter.allow() is True
    print("PASS: time_until_next_token reports correct wait")


def test_invalid_arguments():
    try:
        RateLimiter(capacity=0, refill_per_second=1.0)
    except ValueError:
        pass
    else:
        raise AssertionError("capacity=0 should raise ValueError")
    try:
        RateLimiter(capacity=1, refill_per_second=-1.0)
    except ValueError:
        pass
    else:
        raise AssertionError("negative refill rate should raise ValueError")
    print("PASS: invalid arguments raise ValueError")


def test_real_clock_smoke():
    limiter = RateLimiter(capacity=2, refill_per_second=100.0)
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is False
    print("PASS: real-clock smoke test (burst then deny)")


if __name__ == "__main__":
    test_burst_allowed_up_to_capacity()
    test_refill_over_time()
    test_bucket_capped_at_capacity()
    test_no_refill_when_zero_rate()
    test_time_until_next_token()
    test_invalid_arguments()
    test_real_clock_smoke()
    print("\nAll tests passed.")
