"""Tests for the token-bucket RateLimiter.

Run with: python3 test_rate_limiter.py
Exits non-zero if any check fails.
"""

import time

from rate_limiter import RateLimiter


def check(name, condition):
    if not condition:
        raise AssertionError(f"FAILED: {name}")
    print(f"  PASS: {name}")


def main():
    print("Token-bucket RateLimiter tests")

    # 1. Initial burst: a full bucket of capacity 5 allows 5 requests,
    #    then denies the 6th (bucket empty, negligible refill).
    print("\n1. Burst up to capacity, then deny when empty")
    limiter = RateLimiter(capacity=5, refill_per_second=1)
    results = [limiter.allow() for _ in range(6)]
    check("first 5 requests allowed", results[:5] == [True] * 5)
    check("6th request denied", results[5] is False)

    # 2. Refill over time: with refill 10/sec, ~0.25s earns ~2.5 tokens,
    #    so an empty bucket should allow a couple of requests again.
    print("\n2. Refill after waiting")
    limiter = RateLimiter(capacity=2, refill_per_second=10)
    check("drain bucket (2 allowed)", [limiter.allow(), limiter.allow()] == [True, True])
    check("empty bucket denies", limiter.allow() is False)
    time.sleep(0.25)  # ~2.5 tokens refill (capped at capacity 2)
    check("after refill, request allowed", limiter.allow() is True)
    check("second refilled request allowed", limiter.allow() is True)
    check("bucket empty again after refilled burst", limiter.allow() is False)

    # 3. Capacity cap: long wait must not over-fill beyond capacity.
    print("\n3. Bucket capped at capacity")
    limiter = RateLimiter(capacity=3, refill_per_second=100)
    time.sleep(0.1)  # would earn 10 tokens uncapped
    results = [limiter.allow() for _ in range(4)]
    check("exactly capacity (3) allowed after long wait", results == [True, True, True, False])

    # 4. Zero refill: once drained, never refills.
    print("\n4. Zero refill rate")
    limiter = RateLimiter(capacity=1, refill_per_second=0)
    check("first request allowed", limiter.allow() is True)
    time.sleep(0.05)
    check("no refill at rate 0", limiter.allow() is False)

    # 5. Invalid arguments raise ValueError.
    print("\n5. Validation")
    try:
        RateLimiter(capacity=0, refill_per_second=1)
        check("capacity 0 raises ValueError", False)
    except ValueError:
        check("capacity 0 raises ValueError", True)
    try:
        RateLimiter(capacity=1, refill_per_second=-1)
        check("negative refill raises ValueError", False)
    except ValueError:
        check("negative refill raises ValueError", True)

    print("\nAll tests passed.")


if __name__ == "__main__":
    main()
