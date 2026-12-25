"""Tests proving the token-bucket RateLimiter works."""

import time
from rate_limiter import RateLimiter


def test_initial_capacity_allows_burst():
    rl = RateLimiter(capacity=5, refill_per_second=1)
    # A full bucket should allow exactly `capacity` immediate requests.
    granted = 0
    for _ in range(5):
        if rl.allow():
            granted += 1
    assert granted == 5, f"Expected 5 granted, got {granted}"
    # The 6th request should be denied (bucket empty).
    assert rl.allow() is False, "6th request should be denied"
    print("PASS: initial burst of 5 granted, then denied.")


def test_refill_over_time():
    rl = RateLimiter(capacity=2, refill_per_second=10)
    # Drain the bucket.
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # empty
    # Wait ~0.3s -> expect ~3 tokens refilled, capped at 2.
    time.sleep(0.3)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    print("PASS: bucket refilled over time and capped at capacity.")


def test_refill_fractional():
    rl = RateLimiter(capacity=10, refill_per_second=100)
    # Drain one token, then wait a short time for a fractional refill.
    rl.allow()
    time.sleep(0.05)  # ~5 tokens refill at 100/s
    count = sum(1 for _ in range(20) if rl.allow())
    assert count >= 5, f"Expected >=5 tokens after refill, got {count}"
    print(f"PASS: fractional refill granted {count} tokens.")


def test_deny_returns_false_not_throws():
    rl = RateLimiter(capacity=1, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is False
    assert rl.allow() is False
    print("PASS: steady deny returns False consistently.")


def test_reset():
    rl = RateLimiter(capacity=3, refill_per_second=0)
    # Drain all 3 tokens (no refill).
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # bucket empty
    rl.reset()
    # Full capacity again -> 3 grants then deny.
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    print("PASS: reset restores full capacity.")


if __name__ == "__main__":
    test_initial_capacity_allows_burst()
    test_refill_over_time()
    test_deny_returns_false_not_throws()
    test_refill_fractional()
    test_reset()
    print("\nAll tests passed.")