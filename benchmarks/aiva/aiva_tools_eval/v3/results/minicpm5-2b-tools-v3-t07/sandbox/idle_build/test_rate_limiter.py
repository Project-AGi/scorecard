#!/usr/bin/env python3
"""Test script for rate_limiter.py."""
import time
from rate_limiter import RateLimiter

limiter = RateLimiter(capacity=10, refill_per_second=1.0)

# First burst: bucket starts full, all allowed
results = [limiter.allow() for _ in range(5)]
assert all(results), "First burst should all be allowed"

# Drain the bucket by firing 10 more requests
for _ in range(10):
    limiter.allow()

# Now the bucket should be empty. With refill_per_second=1.0 and no time passing,
# the next allow() should be denied.
results2 = [limiter.allow() for _ in range(5)]
assert not any(results2), "Second burst should all be denied"

print("Test passed: rate limiter correctly allows then rejects.")
