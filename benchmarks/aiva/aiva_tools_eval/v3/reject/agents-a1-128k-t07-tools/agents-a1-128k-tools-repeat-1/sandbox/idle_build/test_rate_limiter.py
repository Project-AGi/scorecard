import time
from rate_limiter import RateLimiter

def test_rate_limiter():
    print("=== Testing Rate Limiter ===\n")

    # Create a limiter with capacity 5 and refill rate 1 token per second
    limiter = RateLimiter(capacity=5, refill_per_second=1)

    # Test 1: Initially should have tokens
    print("Test 1: Initial tokens")
    for i in range(5):
        result = limiter.allow()
        print(f"  Request {i+1}: {'ALLOWED' if result else 'DENIED'}")
    print()

    # Test 2: Bucket should be empty now
    print("Test 2: Bucket empty after consuming all tokens")
    result = limiter.allow()
    print(f"  Request: {'ALLOWED' if result else 'DENIED'}")
    print()

    # Test 3: Wait for refill and test again
    print("Test 3: After waiting 2 seconds, tokens should refill")
    time.sleep(2)
    result = limiter.allow()
    print(f"  Request after 2s wait: {'ALLOWED' if result else 'DENIED'}")
    print()

    # Test 4: Burst capacity - can consume all tokens quickly
    print("Test 4: Burst capacity test")
    limiter2 = RateLimiter(capacity=3, refill_per_second=0.5)
    allowed_count = 0
    for i in range(10):
        if limiter2.allow():
            allowed_count += 1
    print(f"  Of 10 rapid requests, {allowed_count} were allowed (should be 3)")
    print()

    # Test 5: Refill over time
    print("Test 5: Refill over time test")
    limiter3 = RateLimiter(capacity=10, refill_per_second=2)
    # Drain all tokens
    for i in range(10):
        limiter3.allow()
    print("  After draining all tokens...")
    time.sleep(1)
    # Should have refilled ~2 tokens
    allowed = 0
    for i in range(5):
        if limiter3.allow():
            allowed += 1
    print(f"  After 1s wait, {allowed} of 5 rapid requests allowed (should be ~2)")
    print()

    print("=== All tests completed ===")

if __name__ == "__main__":
    test_rate_limiter()
