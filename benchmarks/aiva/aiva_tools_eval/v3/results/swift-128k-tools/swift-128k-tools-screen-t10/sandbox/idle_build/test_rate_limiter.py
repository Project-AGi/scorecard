"""Test script for the token-bucket RateLimiter.

Proves:
  1. A fresh bucket allows exactly `capacity` requests, then denies.
  2. After a short sleep, refilled tokens become available again
     (proving time-based refill works).
  3. The bucket never exceeds capacity (no token accumulation).
"""

import time
from rate_limiter import RateLimiter


def test_burst_then_deny():
    rl = RateLimiter(capacity=3, refill_per_second=10)
    results = [rl.allow() for _ in range(4)]
    assert results == [True, True, True, False], \
        f"expected [T,T,T,F], got {results}"
    print(f"  burst test: {results}  ->  OK (3 allowed, 4th denied)")


def test_refill_after_sleep():
    rl = RateLimiter(capacity=1, refill_per_second=10)
    assert rl.allow() is True          # drain the bucket
    assert rl.allow() is False         # now empty
    time.sleep(0.15)                    # ~1.5 tokens refill at 10/s
    assert rl.allow() is True, "expected a refilled token after sleep"
    print("  refill test: denied while empty, allowed after 0.15s  ->  OK")


def test_no_overfill():
    rl = RateLimiter(capacity=2, refill_per_second=100)
    time.sleep(0.5)                     # would grant 50 tokens if unbounded
    # Only the capacity (2) tokens should be available, not 50.
    allowed = sum(rl.allow() for _ in range(5))
    assert allowed == 2, f"expected exactly 2 tokens, got {allowed}"
    print(f"  overfill test: allowed {allowed}/5 after long idle  ->  OK")


def main():
    print("Running RateLimiter tests...")
    test_burst_then_deny()
    test_refill_after_sleep()
    test_no_overfill()
    print("All tests passed.")


if __name__ == "__main__":
    main()
