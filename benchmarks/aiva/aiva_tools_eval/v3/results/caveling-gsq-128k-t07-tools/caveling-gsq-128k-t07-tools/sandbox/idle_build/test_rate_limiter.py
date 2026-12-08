import time
from rate_limiter import RateLimiter

now = time.monotonic

# Test 1: burst of capacity requests allowed, then denied
limiter = RateLimiter(capacity=5, refill_per_second=1.0)
results = [limiter.allow() for _ in range(7)]
assert results == [True, True, True, True, True, False, False], results
print("Test 1 PASS: burst of 5 allowed, then denied")

# Test 2: refill over time
limiter = RateLimiter(capacity=2, refill_per_second=5.0)
assert limiter.allow() is True
assert limiter.allow() is True
assert limiter.allow() is False
time.sleep(0.3)  # ~1.5 tokens refill
assert limiter.allow() is True
print("Test 2 PASS: tokens refill over time")

# Test 3: capacity cap (no more than capacity tokens)
limiter = RateLimiter(capacity=3, refill_per_second=10.0)
time.sleep(1.0)
assert limiter.allow() is True
assert limiter.allow() is True
assert limiter.allow() is True
assert limiter.allow() is False
print("Test 3 PASS: bucket capped at capacity")

# Test 4: injectable clock (deterministic)
class FakeClock:
    def __init__(self): self.t = 0.0
    def __call__(self): return self.t

clock = FakeClock()
limiter = RateLimiter(capacity=2, refill_per_second=1.0, clock=clock)
assert limiter.allow() is True
assert limiter.allow() is True
assert limiter.allow() is False
clock.t += 0.5
assert limiter.allow() is False  # only 0.5 token refilled
clock.t += 0.5
assert limiter.allow() is True   # 1.0 token refilled
print("Test 4 PASS: deterministic refill math")

print("ALL TESTS PASSED")
