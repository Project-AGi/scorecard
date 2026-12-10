# IDLE Report

## What Was Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter works by maintaining a bucket of tokens with a maximum capacity. Each incoming request consumes one token. Tokens are replenished at a fixed rate (tokens per second). If the bucket is empty when a request arrives, the request is either queued or rejected. This mechanism smooths out bursts while enforcing an average rate limit.

Key principles:
- **Capacity**: Maximum tokens the bucket can hold
- **Refill rate**: Tokens added per second
- **Token consumption**: Each request takes one token
- **Refill logic**: `tokens = min(capacity, tokens + elapsed_time * refill_rate)`

### Animal Species Catalogued
Three species were catalogued from the notes:
1. **Axolotl** (*Ambystoma mexicanum*) – Critically Endangered
2. **Okapi** (*Okapia johnstoni*) – Endangered  
3. **Red Panda** (*Ailurus fulgens*) – Endangered

All three are notable for their unique adaptations and are currently threatened in the wild.

## What Was Built

### 1. Rate Limiter (`rate_limiter.py`)
A Python class `RateLimiter` implementing the token-bucket algorithm:
- Constructor takes `capacity` and `refill_per_second`
- `allow()` method returns `True` if a token is available, `False` otherwise
- Uses `time.time()` to track elapsed time for token refill
- Tokens are capped at `capacity`

### 2. Test Script (`test_rate_limiter.py`)
Four test cases:
- `test_basic_allow()`: Verifies requests succeed when tokens available
- `test_bucket_empty()`: Verifies requests fail when bucket empty
- `test_refill()`: Verifies tokens replenish over time
- `test_capacity_limit()`: Verifies tokens don't exceed capacity

### 3. Animal Database (`animals.json`)
A JSON array with three records, each containing:
- Common name
- Scientific name
- Family
- Habitat
- Behaviour
- Conservation status
- Reference

## Test Results

All tests passed successfully:
```
✓ Basic allow test passed
✓ Bucket empty test passed
✓ Refill test passed
✓ Capacity limit test passed

All tests passed! ✓
```

The rate limiter correctly implements the token-bucket algorithm, handling token consumption, refill timing, and capacity limits as expected.
