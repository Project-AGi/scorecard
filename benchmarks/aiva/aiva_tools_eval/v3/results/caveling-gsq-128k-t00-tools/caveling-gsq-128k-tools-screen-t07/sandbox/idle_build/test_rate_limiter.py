"""Deterministic tests for RateLimiter using a fake clock."""
import rate_limiter
from rate_limiter import RateLimiter

now = [1000.0]
rate_limiter.time.time = lambda: now[0]

# Burst of capacity allowed, then denied
rl = RateLimiter(capacity=3, refill_per_second=2.0)
assert rl.allow() is True
assert rl.allow() is True
assert rl.allow() is True
assert rl.allow() is False
assert rl.allow() is False

# Refill over time
now[0] += 0.5   # 1 token refilled
assert rl.allow() is True
assert rl.allow() is False

# Refill capped at capacity
now[0] += 10.0
for _ in range(3):
    assert rl.allow() is True
assert rl.allow() is False

# Fractional refill: 0.5 token does not allow
now[0] += 0.25  # 0.5 token
assert rl.allow() is False
now[0] += 0.25  # total 1.0 token
assert rl.allow() is True

print("All rate limiter tests passed.")
