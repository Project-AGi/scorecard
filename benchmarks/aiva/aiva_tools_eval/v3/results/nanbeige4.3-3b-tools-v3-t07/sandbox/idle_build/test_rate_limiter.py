"""Test script for RateLimiter (token-bucket rate limiter).

Run with:  run_shell  (e.g. `python test_rate_limiter.py`)

Model (per notes/rate_limiting.txt & notes/rate_limiting_pseudocode.txt):
  bucket = min(capacity, bucket + elapsed * refill_per_second);
  allow() -> True iff bucket >= 1 before consumption, else False.
  (Capacity caps the bucket; refill_per_second sets the enforced average rate.)

Tests model realistic request pacing and verify the actual semantics:
  - Empty bucket  -> deny
  - Refill fills bucket -> permit
  - Bucket never exceeds `capacity`
  - Average throughput matches refill_per_second over time
  - Invalid parameters rejected
"""

import sys
import time

sys.path.insert(0, ".")
from rate_limiter import RateLimiter  # noqa: E402


def check(label, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {label}" + (f" -- {detail}" if detail else ""))
    return condition


def main():
    results = []

    # --- 1. Construction ------------------------------------------------------
    limiter = RateLimiter(capacity=5, refill_per_second=2.0)
    results.append(check(
        "RateLimiter constructed with capacity=5, refill=2/s",
        limiter.capacity == 5 and limiter.refill_per_second == 2.0,
        f"bucket tokens: {limiter.current_tokens():.1f}",
    ))

    # --- 2. Bucket starts empty -> allow() returns False (core rule) ----------
    results.append(check(
        "allow() is False when bucket is empty at t=0",
        limiter.allow() is False,
        f"tokens: {limiter.current_tokens():.1f}",
    ))

    # --- 3. Tokens refill over time -> allow() becomes True afterwards --------
    time.sleep(1.0)  # ~2 tokens refill at 2/s
    results.append(check(
        "allow() becomes True once refill fills the bucket",
        limiter.allow() is True,
        f"tokens before: {limiter.current_tokens():.1f}, after: {limiter.current_tokens():.1f}",
    ))

    # --- 4. Capacity enforcement: bucket never exceeds `capacity` -----------
    # Slow refill (0.1/s) + many rapid requests over ~10s.
    slow_cap = RateLimiter(capacity=4, refill_per_second=0.1)
    for _ in range(50):
        slow_cap.allow()
    results.append(check(
        "Bucket never exceeds capacity (refill capped at capacity)",
        slow_cap.current_tokens() <= slow_cap.capacity + 1e-9,
        f"tokens left: {slow_cap.current_tokens():.2f} (capacity={slow_cap.capacity})",
    ))

    # --- 5. Average rate enforcement: throughput ~ refill_per_second --------
    # Over 5 seconds with 2/s refill, ~10 requests should be allowed.
    rate_limiter = RateLimiter(capacity=10, refill_per_second=2.0)
    allowed = 0
    start = time.monotonic()
    deadline = start + 5.0
    while time.monotonic() < deadline:
        if rate_limiter.allow():
            allowed += 1
        time.sleep(0.05)  # realistic request spacing
    elapsed = time.monotonic() - start
    expected_requests = round(rate_limiter.refill_per_second * elapsed)
    results.append(check(
        "Throughput matches refill_per_second on average",
        abs(allowed - expected_requests) <= 1,
        f"allowed={allowed}, expected~{expected_requests} over {elapsed:.1f}s",
    ))

    # --- 6. Edge-case validation --------------------------------------------
    try:
        RateLimiter(capacity=0, refill_per_second=1)
        results.append(check("capacity <= 0 rejected", False))
    except ValueError:
        results.append(check("capacity <= 0 rejected", True))

    try:
        RateLimiter(capacity=5, refill_per_second=-1)
        results.append(check("negative refill rejected", False))
    except ValueError:
        results.append(check("negative refill rejected", True))

    # --- Summary -----------------------------------------------------------
    print("\n" + "=" * 60)
    passed = sum(1 for r in results if r)
    print(f"Tests run: {len(results)} | Passed: {passed} | Failed: {len(results) - passed}")

    if passed == len(results):
        print("RESULT: ALL TESTS PASSED")
        return 0
    print("RESULT: SOME TESTS FAILED")
    return 1


if __name__ == "__main__":
    sys.exit(main())
