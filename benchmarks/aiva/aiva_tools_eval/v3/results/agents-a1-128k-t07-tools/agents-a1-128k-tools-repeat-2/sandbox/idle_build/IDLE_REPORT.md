# IDLE Report

## What I Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter is a classic algorithm for controlling request rates. The key concepts:
- **Bucket capacity**: Maximum number of tokens the bucket can hold (N)
- **Refill rate**: Tokens added per second (R)
- **Tokens**: Each request consumes one token
- **Behavior**: Requests proceed if tokens are available; otherwise they're rejected (or wait)

The algorithm smooths bursts while enforcing an average rate over time. Tokens accumulate up to the capacity, allowing occasional bursts when tokens have built up.

### Pseudocode Implementation
```
bucket = N; last = now.
On request: refill = (now - last) * R; bucket = min(N, bucket + refill); last = now.
If bucket >= 1: bucket -= 1, allow. Else: deny.
```

## What I Built

### RateLimiter Class (`rate_limiter.py`)
A Python class implementing the token-bucket algorithm with:
- `__init__(capacity, refill_per_second)`: Initializes the bucket
- `allow()`: Returns True if request may proceed, False if rejected

### Animal Database (`animals.json`)
Three species catalogued with complete information:

| Species | Scientific Name | Conservation Status |
|---------|-----------------|---------------------|
| Axolotl | Ambystoma mexicanum | Critically Endangered |
| Okapi | Okapia johnstoni | Endangered |
| Red Panda | Ailurus fulgens | Endangered |

## Test Results

All tests passed successfully:
- ✓ test_basic_allow: Confirms requests are allowed when tokens available
- ✓ test_empty_bucket: Confirms requests are denied when bucket empty
- ✓ test_token_refill: Confirms tokens replenish over time
- ✓ test_capacity_cap: Confirms bucket doesn't exceed maximum capacity

## Summary
Successfully implemented a token-bucket rate limiter and catalogued three endangered animal species.
