"""Test script for the token-bucket RateLimiter.

Uses an injectable clock (`now`) so the tests are deterministic and fast.
"""

from rate_limiter import RateLimiter


def test_burst_allowed_up_to_capacity():
    limiter = RateLimiter(capacity=5, refill_per_second=1.0)
    now = 1000.0
    results = [limiter.allow(now=now) for _ in range(5)]
    assert results == [True, True, True, True, True], results
    assert limiter.allow(now=now) is False, "6th request in same instant should be denied"
    print("PASS: burst allowed up to capacity, then denied")


def test_refill_over_time():
    limiter = RateLimiter(capacity=5, refill_per_second=2.0)
    now = 1000.0
    for _ in range(5):
        assert limiter.allow(now=now)
    assert limiter.allow(now=now) is False
    # 1 second later -> 2 tokens refilled
    now += 1.0
    assert limiter.allow(now=now) is True
    assert limiter.allow(now=now) is True
    assert limiter.allow(now=now) is False
    print("PASS: tokens refill at refill_per_second over time")


def test_refill_capped_at_capacity():
    limiter = RateLimiter(capacity=3, refill_per_second=10.0)
    now = 1000.0
    assert limiter.allow(now=now) is True
    now += 100.0  # long idle
    # bucket must not exceed capacity
    assert limiter.tokens_available(now=now) == 3.0
    print("PASS: refill is capped at capacity")


def test_partial_refill():
    limiter = RateLimiter(capacity=2, refill_per_second=1.0)
    now = 1000.0
    assert limiter.allow(now=now) is True
    assert limiter.allow(now=now) is True
    assert limiter.allow(now=now) is False
    now += 0.5  # half a token refilled -> not enough
    assert limiter.allow(now=now) is False
    now += 0.5  # total 1.0s -> one token
    assert limiter.allow(now=now) is True
    print("PASS: partial refill accumulates correctly")


def test_average_rate_enforced():
    # capacity 2, refill 1/sec: over 10 seconds, at most ~12 requests
    limiter = RateLimiter(capacity=2, refill_per_second=1.0)
    now = 1000.0
    allowed = 0
    for _ in range(100):
        if limiter.allow(now=now):
            allowed += 1
        now += 0.1  # 10 requests per second attempted
    # 2 initial + 10 refilled = 12 max
    assert allowed <= 12, allowed
    assert allowed >= 10, allowed
    print(f"PASS: average rate enforced ({allowed} allowed over 10s)")


def test_real_clock_smoke():
    limiter = RateLimiter(capacity=2, refill_per_second=5.0)
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is False
    print("PASS: real-clock smoke test")


def test_invalid_args():
    for bad in (0, -1):
        try:
            RateLimiter(capacity=bad, refill_per_second=1.0)
            raise AssertionError("expected ValueError for capacity")
        except ValueError:
            pass
        try:
            RateLimiter(capacity=1, refill_per_second=bad)
            raise AssertionError("expected ValueError for refill_per_second")
        except ValueError:
            pass
    print("PASS: invalid arguments rejected")


if __name__ == "__main__":
    test_burst_allowed_up_to_capacity()
    test_refill_over_time()
    test_refill_capped_at_capacity()
    test_partial_refill()
    test_average_rate_enforced()
    test_real_clock_smoke()
    test_invalid_args()
    print("\nAll tests passed.")
