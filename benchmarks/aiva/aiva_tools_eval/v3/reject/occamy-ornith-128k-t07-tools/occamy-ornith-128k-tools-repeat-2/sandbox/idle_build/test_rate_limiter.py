#!/usr/bin/env python3
"""Tests proving the token-bucket RateLimiter works correctly."""

import time
from rate_limiter import RateLimiter


def test_basic_allow_and_deny():
    """A fresh limiter allows one request per available token."""
    rl = RateLimiter(capacity=3, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # bucket empty
    assert rl.allow() is False  # still empty
    print("PASS: basic allow/deny with no refill")


def test_refill_over_time():
    """Tokens refill at the configured rate, capping at capacity."""
    rl = RateLimiter(capacity=2, refill_per_second=10)
    # Drain the bucket.
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    # Wait ~0.5s => ~5 tokens refilled, but capped at 2.
    time.sleep(0.5)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    print("PASS: refill over time (capped at capacity)")


def test_burst_then_throttle():
    """Burst capacity is smoothed into a sustained average rate."""
    rl = RateLimiter(capacity=5, refill_per_second=20)
    # Burst: consume 5 tokens immediately.
    allowed = sum(1 for _ in range(5) if rl.allow())
    assert allowed == 5
    assert rl.allow() is False
    # Wait 0.5s at 20/s => up to 10 tokens could refill, but the bucket
    # is capped at 5, so only 5 become available.
    time.sleep(0.5)
    allowed_again = sum(1 for _ in range(10) if rl.allow())
    assert allowed_again == 5
    print("PASS: burst then throttle")


def test_sustained_rate_via_timing():
    """Draining N tokens at steady rate R takes ~N/R seconds."""
    rl = RateLimiter(capacity=100, refill_per_second=100)
    # Drain a known amount first so we measure steady-state refill.
    for _ in range(100):
        rl.allow()
    # Now collect 50 more tokens; at 100/s this should take ~0.5s.
    n = 50
    start = time.monotonic()
    count = 0
    while count < n:
        if rl.allow():
            count += 1
    elapsed = time.monotonic() - start
    expected = n / rl.refill_per_second  # 0.5s
    # Allow generous tolerance for scheduling jitter.
    assert 0.35 <= elapsed <= 0.75, f"expected ~{expected:.2f}s, got {elapsed:.3f}s"
    print(f"PASS: sustained rate ({n} tokens in {elapsed:.3f}s, ~{expected:.2f}s expected)")


def test_reset():
    """Reset restores the bucket to full capacity."""
    rl = RateLimiter(capacity=2, refill_per_second=0)
    rl.allow()
    rl.allow()
    assert rl.allow() is False
    rl.reset()
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    print("PASS: reset restores full capacity")


def test_tokens_property():
    """tokens property reflects current available tokens after refill."""
    rl = RateLimiter(capacity=3, refill_per_second=0)
    assert rl.tokens == 3
    rl.allow()
    assert rl.tokens == 2
    print("PASS: tokens property")


def test_invalid_args():
    """Negative capacity and refill rates are rejected."""
    try:
        RateLimiter(capacity=-1, refill_per_second=1)
        assert False, "should have raised"
    except ValueError:
        pass
    try:
        RateLimiter(capacity=1, refill_per_second=-1)
        assert False, "should have raised"
    except ValueError:
        pass
    print("PASS: invalid args rejected")


if __name__ == "__main__":
    test_basic_allow_and_deny()
    test_refill_over_time()
    test_burst_then_throttle()
    test_sustained_rate_via_timing()
    test_reset()
    test_tokens_property()
    test_invalid_args()
    print("\nAll tests passed.")
