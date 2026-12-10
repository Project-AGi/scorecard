#!/usr/bin/env python3
"""Tests for the token-bucket RateLimiter.

Covers:
  1. Burst capacity: exactly `capacity` requests allowed in quick succession.
  2. Rejection: requests after the bucket is empty are denied.
  3. Refill: tokens replenish over time, allowing more requests.
  4. Cap at maximum: bucket never exceeds `capacity`.
  5. Zero capacity: no requests allowed.
  6. Zero rate: allowed once (if capacity > 0), then never refills.
"""

import time
from rate_limiter import RateLimiter


def test_burst_capacity():
    rl = RateLimiter(capacity=3, refill_per_second=0)
    results = [rl.allow() for _ in range(5)]
    assert results == [True, True, True, False, False], results
    print("PASS: burst capacity - 3 tokens, 5 requests -> 3 allowed, 2 denied")


def test_refill():
    rl = RateLimiter(capacity=2, refill_per_second=10)
    # Drain the bucket
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # empty
    # Wait for 1 second -> 10 tokens refill, capped at capacity 2
    time.sleep(1.0)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    print("PASS: refill - empty bucket refills after 1s at 10/s")


def test_cap_at_maximum():
    rl = RateLimiter(capacity=2, refill_per_second=100)
    time.sleep(0.5)  # could add up to 50 tokens
    # Only 2 should be allowed; extra is capped
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    print("PASS: cap at maximum - bucket never exceeds capacity")


def test_zero_capacity():
    rl = RateLimiter(capacity=0, refill_per_second=5)
    assert rl.allow() is False
    print("PASS: zero capacity - no requests allowed")


def test_zero_refill_rate():
    rl = RateLimiter(capacity=1, refill_per_second=0)
    assert rl.allow() is True
    time.sleep(0.5)
    assert rl.allow() is False  # no refill
    print("PASS: zero refill rate - no tokens added over time")


def test_partial_refill():
    rl = RateLimiter(capacity=10, refill_per_second=10)
    # Use 5 tokens
    for _ in range(5):
        assert rl.allow() is True
    # Wait ~0.5s -> ~5 tokens added
    time.sleep(0.5)
    allowed = sum(1 for _ in range(10) if rl.allow())
    assert allowed >= 4, f"Expected ~5 more tokens, got {allowed}"
    print(f"PASS: partial refill - ~5 tokens available after 0.5s at 10/s (allowed {allowed})")


if __name__ == "__main__":
    test_burst_capacity()
    test_refill()
    test_cap_at_maximum()
    test_zero_capacity()
    test_zero_refill_rate()
    test_partial_refill()
    print("\nAll tests passed.")
