from rate_limiter import RateLimiter
import time

def test_basic():
    # Test with small bucket, high refill (should allow many requests quickly)
    limiter = RateLimiter(capacity=5, refill_per_second=10)
    print("Test 1: 5 tokens, 10 refills/sec")
    for i in range(12):
        allowed = limiter.allow()
        print(f"  request {i}: {allowed}")
        time.sleep(0.01)

    # Test with larger bucket, slower refill (should allow fewer requests)
    limiter = RateLimiter(capacity=100, refill_per_second=2)
    print("\nTest 2: 100 tokens, 2 refills/sec")
    for i in range(6):
        allowed = limiter.allow()
        print(f"  request {i}: {allowed}")
        time.sleep(0.1)

if __name__ == "__main__":
    test_basic()