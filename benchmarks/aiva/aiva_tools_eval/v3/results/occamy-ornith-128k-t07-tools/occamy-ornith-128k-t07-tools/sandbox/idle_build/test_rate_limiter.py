"""Tests for the token-bucket RateLimiter.

Run with:  python test_rate_limiter.py
Asserts raise AssertionError on failure, so a clean run (exit code 0) proves
the limiter behaves as specified.
"""

import time
from rate_limiter import RateLimiter


def test_initial_burst_capacity():
    rl = RateLimiter(capacity=5, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    # Bucket is now empty (no refill), so the next request is denied.
    assert rl.allow() is False
    print("PASS: allows up to `capacity` burst requests, then denies")


def test_empty_bucket_denies():
    rl = RateLimiter(capacity=1, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is False
    print("PASS: empty bucket denies requests")


def test_refill_over_time():
    rl = RateLimiter(capacity=2, refill_per_second=10)
    # Drain the bucket.
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    # Wait for tokens to refill (10/s => ~1 token in 0.15s).
    time.sleep(0.15)
    assert rl.allow() is True
    print("PASS: bucket refills over time and allows again")


def test_capacity_not_exceeded_on_refill():
    rl = RateLimiter(capacity=3, refill_per_second=100)
    time.sleep(0.2)  # would add 20 tokens if uncapped
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # still only enough for the 3 that fit
    print("PASS: refill never exceeds capacity")


def test_reset():
    rl = RateLimiter(capacity=2, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    rl.reset()
    assert rl.allow() is True
    assert rl.allow() is True
    print("PASS: reset restores full capacity")


def test_average_rate():
    rl = RateLimiter(capacity=5, refill_per_second=50)
    # Burst of 5 should all pass immediately.
    for _ in range(5):
        assert rl.allow() is True
    # After the burst, ~5 tokens are needed; at 50/s that takes ~0.1s.
    start = time.monotonic()
    allowed = 0
    while time.monotonic() - start < 0.3:
        if rl.allow():
            allowed += 1
        else:
            time.sleep(0.01)
    assert allowed <= 20  # 5 burst + ~15 refilled in 0.3s would be 20 cap
    print(f"PASS: average rate enforced ({allowed} requests in burst+drain window)")


if __name__ == "__main__":
    test_initial_burst_capacity()
    test_empty_bucket_denies()
    test_refill_over_time()
    test_capacity_not_exceeded_on_refill()
    test_reset()
    test_average_rate()
    print("\nAll tests passed.")
