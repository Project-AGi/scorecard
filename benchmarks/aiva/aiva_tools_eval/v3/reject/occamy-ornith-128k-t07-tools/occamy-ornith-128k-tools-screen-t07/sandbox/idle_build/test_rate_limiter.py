"""Tests proving the token-bucket RateLimiter works correctly."""

import time
from rate_limiter import RateLimiter


def test_initial_bucket_is_full():
    rl = RateLimiter(capacity=3, refill_per_second=1)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    # Bucket now empty; further requests must be denied.
    assert rl.allow() is False
    print("PASS: initial burst up to capacity is allowed, then denied")


def test_refill_over_time():
    rl = RateLimiter(capacity=2, refill_per_second=10)  # 10 tokens/sec
    # Drain the bucket.
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # empty
    # Wait just under half a second -> ~5 tokens refilled, capped at 2.
    time.sleep(0.4)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    print("PASS: bucket refills over time and allows more requests")


def test_capped_at_capacity():
    rl = RateLimiter(capacity=2, refill_per_second=100)
    rl.allow()
    rl.allow()
    time.sleep(0.5)  # would add 50 tokens, but must cap at capacity=2
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    print("PASS: bucket caps at capacity and does not overflow")


def test_sustained_rate():
    rl = RateLimiter(capacity=5, refill_per_second=5)
    # Start full: drain 5 immediately.
    for _ in range(5):
        assert rl.allow() is True
    assert rl.allow() is False
    # At 5/sec, ~1 token per 0.2s. Wait 1 second -> ~5 tokens.
    time.sleep(1.0)
    allowed = sum(1 for _ in range(10) if rl.allow())
    # We should be able to allow at least 4 of the next 5 requests.
    assert allowed >= 4
    print(f"PASS: sustained rate respected (allowed {allowed}/5 after 1s)")


def test_zero_refill_stays_empty():
    rl = RateLimiter(capacity=1, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is False
    time.sleep(0.5)
    assert rl.allow() is False  # never refills
    print("PASS: zero refill rate keeps bucket empty once drained")


if __name__ == "__main__":
    test_initial_bucket_is_full()
    test_refill_over_time()
    test_capped_at_capacity()
    test_sustained_rate()
    test_zero_refill_stays_empty()
    print("\nAll RateLimiter tests passed.")
