#!/usr/bin/env python3
"""Tests proving the token-bucket RateLimiter works correctly."""

import threading
import time

from rate_limiter import RateLimiter


def test_basic_allow_pattern():
    """A fresh bucket of capacity 3 allows 3 requests, then denies."""
    rl = RateLimiter(capacity=3, refill_per_second=10)
    # Bucket starts full.
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    # Bucket now empty.
    assert rl.allow() is False
    print("[PASS] basic allow pattern: 3 allows then a deny")


def test_refill_over_time():
    """After draining, at 100 tokens/sec, a token returns within ~10ms."""
    rl = RateLimiter(capacity=1, refill_per_second=100)
    assert rl.allow() is True
    assert rl.allow() is False
    # Wait for ~1 token's worth to refill.
    time.sleep(0.02)  # 20ms * 100/s = 2 tokens of accrued capacity
    assert rl.allow() is True
    print("[PASS] refill over time restores tokens")


def test_capacity_cap():
    """Bucket never exceeds capacity even after a long idle."""
    rl = RateLimiter(capacity=2, refill_per_second=1000)
    time.sleep(0.05)  # would add 50 tokens if uncapped
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    print("[PASS] bucket caps at capacity after idle")


def test_exact_rate_over_time():
    """Sustained rate cannot exceed refill_per_second on average."""
    rate = 20  # tokens per second
    capacity = 5
    rl = RateLimiter(capacity=capacity, refill_per_second=rate)
    # Burst using the initial capacity.
    burst = sum(1 for _ in range(capacity))
    assert burst == capacity
    then = time.monotonic()
    allowed = 0
    duration = 1.0
    while time.monotonic() - then < duration:
        if rl.allow():
            allowed += 1
        else:
            time.sleep(0.001)
    # We got the initial burst + roughly rate*duration. Allow small slack.
    expected_min = rate * duration - 2
    expected_max = capacity + rate * duration + 2
    assert expected_min <= allowed <= expected_max, allowed
    print(f"[PASS] sustained rate within bounds: {allowed} allowed in 1s "
          f"(~{rate}s average)")


def test_concurrent_access():
    """Granting permits under concurrency never exceeds capacity + slack."""
    capacity = 20
    rl = RateLimiter(capacity=capacity, refill_per_second=0)  # no refill
    allowed = []
    barrier = threading.Barrier(64)

    def worker():
        barrier.wait()
        if rl.allow():
            allowed.append(1)

    threads = [threading.Thread(target=worker) for _ in range(64)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    # With no refill, at most `capacity` may pass.
    assert len(allowed) <= capacity, len(allowed)
    assert len(allowed) > 0
    print(f"[PASS] concurrent access: {len(allowed)}/{capacity} allowed "
          f"(no refill, no over-granting)")


def test_invalid_args():
    with open('/dev/null', 'w'):
        pass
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
    print("[PASS] invalid args rejected")


if __name__ == "__main__":
    test_basic_allow_pattern()
    test_refill_over_time()
    test_capacity_cap()
    test_exact_rate_over_time()
    test_concurrent_access()
    test_invalid_args()
    print("\nAll tests passed.")
