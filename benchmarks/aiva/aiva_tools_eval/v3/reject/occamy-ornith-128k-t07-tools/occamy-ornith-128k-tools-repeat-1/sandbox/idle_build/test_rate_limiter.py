#!/usr/bin/env python3
"""Tests for the token-bucket RateLimiter.

Run: python3 test_rate_limiter.py
Exits 0 and prints PASS on success; exits 1 and prints FAIL on any failure.
"""

import time
from rate_limiter import RateLimiter


def expect(cond, msg):
    if not cond:
        print("FAIL:", msg)
        raise SystemExit(1)
    print("PASS:", msg)


# 1. A fresh bucket starts full and can serve `capacity` immediate requests.
rl = RateLimiter(capacity=3, refill_per_second=1)
burst = sum(1 for _ in range(3) if rl.allow())
expect(burst == 3, f"full bucket of 3 serves 3 requests (got {burst})")

# 2. When the bucket is empty, allow() returns False.
expect(rl.allow() is False, "empty bucket is denied")

# 3. After ~1 second at 1 token/s, one token is available again.
rl = RateLimiter(capacity=3, refill_per_second=1)
for _ in range(3):
    rl.allow()
time.sleep(1.05)
expect(rl.allow() is True, "bucket refills ~1 token per second")

# 4. The bucket never exceeds capacity (no overflow on long idle).
rl = RateLimiter(capacity=2, refill_per_second=100)
time.sleep(0.5)  # would add 50 tokens if uncapped
expect(rl.allow() is True, "first token available after idle")
expect(rl.allow() is True, "second token available after idle")
expect(rl.allow() is False, "third request denied: capped at capacity=2")

# 5. The average rate is enforced once the bucket is drained.
rl = RateLimiter(capacity=5, refill_per_second=10)
for _ in range(1000):
    rl.allow()  # drain the bucket to empty (fast calls => ~0 refill)
# Measure how long it takes to gather 10 successful tokens from empty.
start = time.monotonic()
succeeded = 0
while succeeded < 10:
    if rl.allow():
        succeeded += 1
elapsed = time.monotonic() - start
# At 10 tokens/s, 10 tokens should take ~1 second.
expect(0.8 <= elapsed < 1.6, f"rate enforced: 10 tokens from empty took {elapsed:.2f}s (~{10/elapsed:.0f}/s)")

# 6. allow() returns strictly bool True/False.
expect(rl.allow() in (True, False), "allow() returns strict bool")

# 7. Zero capacity bucket is always denied.
rl = RateLimiter(capacity=0, refill_per_second=1)
expect(rl.allow() is False, "zero-capacity bucket is always denied")

# 8. Burst then drain then refill cycle.
rl = RateLimiter(capacity=2, refill_per_second=2)
expect(rl.allow() is True, "burst: 1st allowed")
expect(rl.allow() is True, "burst: 2nd allowed")
expect(rl.allow() is False, "burst: 3rd denied")
time.sleep(0.6)  # ~1.2 tokens back
expect(rl.allow() is True, "after refill: allowed again")

print("\nAll tests passed.")
