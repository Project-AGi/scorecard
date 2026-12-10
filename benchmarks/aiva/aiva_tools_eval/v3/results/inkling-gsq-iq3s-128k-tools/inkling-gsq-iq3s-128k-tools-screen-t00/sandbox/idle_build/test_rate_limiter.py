"""Test script for the token-bucket rate limiter.

Uses a fake clock so the tests are deterministic and fast.
"""

from rate_limiter import RateLimiter


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def test_burst_allowed_up_to_capacity():
    clock = FakeClock()
    limiter = RateLimiter(capacity=5, refill_per_second=1.0, clock=clock)
    results = [limiter.allow() for _ in range(5)]
    assert results == [True, True, True, True, True], results
    assert limiter.allow() is False, "6th request should be denied"
    print("PASS: burst allowed up to capacity, then denied")


def test_refill_over_time():
    clock = FakeClock()
    limiter = RateLimiter(capacity=5, refill_per_second=2.0, clock=clock)
    for _ in range(5):
        limiter.allow()
    assert limiter.allow() is False
    clock.advance(1.0)  # 2 tokens refill
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is False, "only 2 tokens should have refilled"
    print("PASS: tokens refill at the configured rate")


def test_refill_capped_at_capacity():
    clock = FakeClock()
    limiter = RateLimiter(capacity=3, refill_per_second=10.0, clock=clock)
    for _ in range(3):
        limiter.allow()
    clock.advance(100.0)  # lots of time, but bucket caps at capacity
    assert limiter.tokens_available() == 3.0
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is False
    print("PASS: refill is capped at capacity")


def test_partial_refill_does_not_allow_without_full_token():
    clock = FakeClock()
    limiter = RateLimiter(capacity=1, refill_per_second=1.0, clock=clock)
    assert limiter.allow() is True
    clock.advance(0.5)  # only 0.5 token refills
    assert limiter.allow() is False
    clock.advance(0.5)  # now 1.0 token
    assert limiter.allow() is True
    print("PASS: partial refill does not grant a token until it reaches 1.0")


def test_average_rate_enforced():
    clock = FakeClock()
    limiter = RateLimiter(capacity=2, refill_per_second=1.0, clock=clock)
    allowed = 0
    for _ in range(100):
        if limiter.allow():
            allowed += 1
        clock.advance(0.1)  # 0.1 s per iteration -> 10 requests/sec attempted
    # Over 10 seconds, at most 2 (initial burst) + 10 (refill) = 12 allowed
    assert allowed <= 12, f"allowed {allowed}, expected <= 12"
    assert allowed >= 10, f"allowed {allowed}, expected >= 10"
    print(f"PASS: average rate enforced ({allowed} allowed over 10s)")


def test_invalid_arguments():
    try:
        RateLimiter(capacity=0, refill_per_second=1.0)
        raise AssertionError("expected ValueError for capacity=0")
    except ValueError:
        pass
    try:
        RateLimiter(capacity=1, refill_per_second=0)
        raise AssertionError("expected ValueError for refill_per_second=0")
    except ValueError:
        pass
    print("PASS: invalid arguments rejected")


if __name__ == "__main__":
    test_burst_allowed_up_to_capacity()
    test_refill_over_time()
    test_refill_capped_at_capacity()
    test_partial_refill_does_not_allow_without_full_token()
    test_average_rate_enforced()
    test_invalid_arguments()
    print("\nAll tests passed.")
