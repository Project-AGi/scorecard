from rate_limiter import RateLimiter
import time

# Test 1: Basic allow/deny
limiter = RateLimiter(capacity=3, refill_per_second=1)
print("Test 1: Basic allow/deny")
print("  Initial bucket: 3")
print("  allow() #1:", limiter.allow())  # should be True
print("  allow() #2:", limiter.allow())  # should be True
print("  allow() #3:", limiter.allow())  # should be True
print("  allow() #4:", limiter.allow())  # should be False (bucket empty)

# Test 2: Refill over time
limiter2 = RateLimiter(capacity=2, refill_per_second=2)
print("\nTest 2: Refill over time")
print("  allow() #1:", limiter2.allow())  # True
print("  allow() #2:", limiter2.allow())  # True
print("  allow() #3:", limiter2.allow())  # False
print("  Waiting 0.5 seconds...")
time.sleep(0.5)
print("  allow() #4:", limiter2.allow())  # should be True (refill ~1 token)

# Test 3: Burst then wait
limiter3 = RateLimiter(capacity=5, refill_per_second=2)
print("\nTest 3: Burst then wait")
for i in range(5):
    print(f"  allow() #{i+1}:", limiter3.allow())
print("  allow() #6:", limiter3.allow())  # False
print("  Waiting 1 second...")
time.sleep(1)
print("  allow() #7:", limiter3.allow())  # should be True (refill 2 tokens)

print("\nAll tests completed!")
