import time
from rate_limiter import RateLimiter

# Burst of capacity 3, refill 2/sec
lim = RateLimiter(capacity=3, refill_per_second=2.0)
results = [lim.allow() for _ in range(3)]
assert results == [True, True, True], results
assert lim.allow() is False  # bucket empty

# Wait for refill
time.sleep(0.6)  # ~1.2 tokens
assert lim.allow() is True
assert lim.allow() is False

# Refill caps at capacity
time.sleep(1.0)
assert lim.allow() is True
assert lim.allow() is True
assert lim.allow() is False

# Fresh limiter starts full
lim2 = RateLimiter(capacity=1, refill_per_second=1.0)
assert lim2.allow() is True
assert lim2.allow() is False

print("All rate limiter tests passed.")
