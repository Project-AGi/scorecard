"""Tests proving the token-bucket RateLimiter works."""

import time
from rate_limiter import RateLimiter


def test_initial_burst_capacity():
    rl = RateLimiter(capacity=5, refill_per_second=1)
    # Bucket starts full, so the first 5 requests are allowed in a burst.
    results = [rl.allow() for _ in range(5)]
    assert all(results), "first 5 requests should all be allowed"
    # The 6th request should find the bucket empty.
    assert not rl.allow(), "6th request should be denied (bucket empty)"
    print("PASS: burst capacity of 5 allowed, 6th denied")


def test_empty_bucket_denies():
    rl = RateLimiter(capacity=2, refill_per_second=0)
    assert rl.allow()
    assert rl.allow()
    assert not rl.allow()
    assert not rl.allow()
    print("PASS: empty bucket denies requests")


def test_refill_over_time():
    rl = RateLimiter(capacity=3, refill_per_second=10)
    # Drain the bucket.
    for _ in range(3):
        assert rl.allow()
    assert not rl.allow()
    # Wait just over 1 second -> ~10 tokens refilled (capped at 3).
    time.sleep(1.1)
    assert rl.allow(), "should allow after refill"
    print("PASS: bucket refills over time")


def test_refill_rate_proportional():
    rl = RateLimiter(capacity=10, refill_per_second=5)
    # Drain completely.
    for _ in range(10):
        assert rl.allow()
    assert not rl.allow()
    # After 0.5s at 5/s we expect ~2.5 tokens -> allow ~2 requests.
    time.sleep(0.5)
    allowed = sum(1 for _ in range(5) if rl.allow())
    assert 2 <= allowed <= 3, f"expected ~2-3 allows, got {allowed}"
    print(f"PASS: refill rate proportional ({allowed} allowed after 0.5s)")


def test_capacity_cap():
    rl = RateLimiter(capacity=2, refill_per_second=100)
    time.sleep(0.5)  # would add 50 tokens, but capped at capacity.
    assert rl.tokens <= 2, "bucket must not exceed capacity"
    print("PASS: bucket capped at capacity")


def test_zero_refill_no_recovery():
    rl = RateLimiter(capacity=1, refill_per_second=0)
    assert rl.allow()
    time.sleep(0.2)
    assert not rl.allow(), "zero refill never recovers"
    print("PASS: zero refill never recovers")


if __name__ == "__main__":
    test_initial_burst_capacity()
    test_empty_bucket_denies()
    test_refill_over_time()
    test_refill_rate_proportional()
    test_capacity_cap()
    test_zero_refill_no_recovery()
    print("\nAll tests passed.")
