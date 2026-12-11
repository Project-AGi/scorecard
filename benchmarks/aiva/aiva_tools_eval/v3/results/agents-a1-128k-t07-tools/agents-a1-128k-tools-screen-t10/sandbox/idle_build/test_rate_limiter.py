"""Tests for token bucket rate limiter.

These tests demonstrate the behavior of the RateLimiter class.
"""
import time
import subprocess
import sys


def print_result(test_name, passed, details=""):
    """Print test result in readable format."""
    result = "✓ PASS" if passed else "✗ FAIL"
    print(f"{result}: {test_name}")
    if details:
        print(f"  {details}")


def test_basic_allow():
    """Test that immediate requests are allowed up to capacity."""
    print("\n=== Test: Basic Allow ===")
    limiter = RateLimiter(capacity=3, refill_per_second=0)
    result = []

    for i in range(5):
        result.append(limiter.allow())

    expected = [True, True, True, False, False]
    passed = result == expected
    print(f"  Results: {result}")
    print(f"  Expected: {expected}")
    print_result("Basic Allow (3 capacity, no refill)", passed)
    return passed


def test_refill_over_time():
    """Test that tokens refill after waiting."""
    print("\n=== Test: Refill Over Time ===")
    limiter = RateLimiter(capacity=3, refill_per_second=2)

    # Exhaust the bucket
    for _ in range(3):
        limiter.allow()

    # Wait for refill (1 second = 2 tokens)
    time.sleep(1)

    # Should have 2 tokens now
    results = [limiter.allow(), limiter.allow(), limiter.allow()]
    expected = [True, True, False]
    passed = results == expected
    print(f"  Results after 1s wait: {results}")
    print(f"  Expected: {expected}")
    print_result("Refill over time (2 tokens/sec)", passed)
    return passed


def test_average_rate():
    """Test that the average rate matches refill_per_second."""
    print("\n=== Test: Average Rate ===")
    limiter = RateLimiter(capacity=3, refill_per_second=2)

    # Initial burst
    start = time.time()
    burst_allowed = 0
    while limiter.allow():
        burst_allowed += 1

    # After waiting 3 seconds, should allow 6 more requests (2 * 3)
    time.sleep(3)

    allowed_after_wait = 0
    for _ in range(10):
        if limiter.allow():
            allowed_after_wait += 1
        else:
            break

    elapsed = time.time() - start
    total_allowed = burst_allowed + allowed_after_wait
    expected_rate = 3 + (2 * 3)  # Initial + refill
    print(f"  Total allowed in {elapsed:.2f}s: {total_allowed}")
    print(f"  Expected (approx): {expected_rate}")
    passed = total_allowed == expected_rate
    print_result("Rate over time", passed)
    return passed


def test_refill_no_overfill():
    """Test that tokens don't exceed capacity."""
    print("\n=== Test: No Overfill ===")
    limiter = RateLimiter(capacity=3, refill_per_second=10)

    # Wait longer than needed to refill
    time.sleep(1)

    # Should still only have capacity tokens
    allowed = 0
    for i in range(10):
        if limiter.allow():
            allowed += 1
        else:
            break

    passed = allowed == 3
    print(f"  Allowed after 1s wait: {allowed} (should be 3)")
    print_result("No overfill beyond capacity", passed)
    return passed


def main():
    """Run all tests and report results."""
    from rate_limiter import RateLimiter

    print("Token Bucket Rate Limiter Tests")
    print(f"Python: {sys.version}")

    tests = [
        test_basic_allow,
        test_refill_over_time,
        test_average_rate,
        test_refill_no_overfill,
    ]

    results = []
    for test in tests:
        results.append(test())

    summary = f"{sum(results)}/{len(results)} tests passed"
    print(f"\n{'=' * 50}")
    print(f"SUMMARY: {summary}")

    return all(results)


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
