"""Tests for RateLimiter (token-bucket rate limiter).

Run with:  python3 test_rate_limiter.py
Exits 0 if all checks pass, 1 otherwise.

Uses an injected ``now`` timestamp for deterministic, fast tests,
plus one real-time check that the bucket refills.
"""

import time

from rate_limiter import RateLimiter

failures = []


def check(name, condition):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {name}")
    if not condition:
        failures.append(name)


def main():
    # 1. Initial bucket is full: capacity requests allowed, then denied.
    rl = RateLimiter(capacity=3, refill_per_second=1)
    t = 1000.0
    check("initial burst of capacity (3) allowed",
          [rl.allow(now=t) for _ in range(3)] == [True, True, True])
    check("4th request denied when bucket empty", rl.allow(now=t) is False)

    # 2. Refill: after 1 second at 1 token/sec, exactly one more allowed.
    check("after 1s refill, one request allowed", rl.allow(now=t + 1.0) is True)
    check("next request denied again", rl.allow(now=t + 1.0) is False)

    # 3. Fractional refill accumulates: 0.5s -> 0.5 token (not enough),
    #    another 0.5s -> 1.0 token (enough).
    check("0.5s refill not enough (0.5 token)", rl.allow(now=t + 1.5) is False)
    check("another 0.5s reaches 1 token", rl.allow(now=t + 2.0) is True)

    # 4. Bucket is capped at capacity: long idle time does not overfill.
    rl2 = RateLimiter(capacity=2, refill_per_second=10)
    check("idle 100s still only 2 tokens (cap)",
          [rl2.allow(now=2000.0) for _ in range(3)] == [True, True, False])

    # 5. Zero refill rate: initial burst only, never refills.
    rl3 = RateLimiter(capacity=1, refill_per_second=0)
    check("zero-refill: first allowed", rl3.allow(now=3000.0) is True)
    check("zero-refill: later still denied", rl3.allow(now=3100.0) is False)

    # 6. Constructor validation.
    try:
        RateLimiter(capacity=0, refill_per_second=1)
        check("capacity=0 raises ValueError", False)
    except ValueError:
        check("capacity=0 raises ValueError", True)
    try:
        RateLimiter(capacity=1, refill_per_second=-1)
        check("negative refill raises ValueError", False)
    except ValueError:
        check("negative refill raises ValueError", True)

    # 7. Real-time smoke test: small bucket refills in real time.
    rl4 = RateLimiter(capacity=1, refill_per_second=20)  # 1 token / 50ms
    check("real-time: first allowed", rl4.allow() is True)
    check("real-time: immediate second denied", rl4.allow() is False)
    time.sleep(0.06)
    check("real-time: refilled after ~60ms", rl4.allow() is True)

    print()
    if failures:
        print(f"RESULT: {len(failures)} FAILURE(S): {failures}")
        return 1
    print("RESULT: ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
