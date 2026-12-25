import time
from rate_limiter import RateLimiter

# Burst test: capacity 3, refill 2/s
lim = RateLimiter(capacity=3, refill_per_second=2.0)
results = [lim.allow() for _ in range(5)]
print("immediate burst:", results)
assert results == [True, True, True, False, False], results

# Wait for refill: 0.5s -> 1 token
time.sleep(0.5)
assert lim.allow() is True
assert lim.allow() is False

# Refill is capped at capacity
time.sleep(10)
lim2 = RateLimiter(capacity=3, refill_per_second=2.0)
# drain fully
for _ in range(3):
    lim2.allow()
time.sleep(10)
assert lim2.allow() is True  # bucket refilled to cap, then one consumed
# cap check: tokens never exceed capacity
lim3 = RateLimiter(capacity=2, refill_per_second=5.0)
time.sleep(1)
assert lim3.available == 2.0  # capped at capacity
print("refill cap OK")

# Deny until enough time passes
lim4 = RateLimiter(capacity=1, refill_per_second=1.0)
assert lim4.allow() is True
assert lim4.allow() is False
time.sleep(1.05)
assert lim4.allow() is True

# Validation
try:
    RateLimiter(capacity=0, refill_per_second=1)
    raise AssertionError("should raise")
except ValueError:
    pass

print("ALL TESTS PASSED")
