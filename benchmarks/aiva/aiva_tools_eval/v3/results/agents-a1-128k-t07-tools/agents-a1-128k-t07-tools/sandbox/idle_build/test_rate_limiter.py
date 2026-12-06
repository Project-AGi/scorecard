import time
from rate_limiter import RateLimiter

def test_rate_limiter():
    # Test 1: Initial tokens should allow requests
    limiter = RateLimiter(capacity=3, refill_per_second=1)
    print("Test 1: Initial capacity")
    for i in range(3):
        result = limiter.allow()
        print(f"  Request {i+1}: {'ALLOWED' if result else 'DENIED'}")
    print()

    # Test 2: Bucket empty after using all tokens
    print("Test 2: Bucket empty")
    for i in range(3):
        result = limiter.allow()
        print(f"  Request {i+1}: {'ALLOWED' if result else 'DENIED'}")
    print()

    # Test 3: Wait and tokens should refill
    print("Test 3: After waiting 0.5 seconds (refill=0.5 tokens)")
    time.sleep(0.5)
    for i in range(3):
        result = limiter.allow()
        print(f"  Request {i+1}: {'ALLOWED' if result else 'DENIED'}")
    print()

    # Test 4: Rapid requests after waiting
    print("Test 4: After waiting 2 seconds (refill=2 tokens)")
    time.sleep(2)
    for i in range(3):
        result = limiter.allow()
        print(f"  Request {i+1}: {'ALLOWED' if result else 'DENIED'}")
    print()

    # Test 5: Burst limit enforced
    print("Test 5: Burst limit (capacity=2)")
    limiter2 = RateLimiter(capacity=2, refill_per_second=10)
    results = []
    for i in range(5):
        results.append(limiter2.allow())
    print(f"  Results: {results}")
    print()

    print("All tests completed!")

if __name__ == "__main__":
    test_rate_limiter()
