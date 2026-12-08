# IDLE Report

## What Was Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter works by maintaining a bucket of tokens up to a maximum capacity. Each incoming request consumes one token. Tokens are refilled at a constant rate (tokens per second). If the bucket is empty, the request is either delayed or rejected. This mechanism smooths out bursts while enforcing an average rate limit.

Key principles:
- **Capacity**: Maximum tokens the bucket can hold
- **Refill rate**: Tokens added per second
- **Token consumption**: Each request takes one token
- **Refill logic**: Tokens = min(capacity, current_tokens + elapsed_time * refill_rate)

### Animal Species Catalogued
Three species were catalogued from the notes:
1. **Axolotl** (*Ambystoma mexicanum*) – Critically Endangered, neotenic salamander from Mexico
2. **Okapi** (*Okapia johnstoni*) – Endangered, solitary herbivore from Congo rainforests
3. **Red Panda** (*Ailurus fulgens*) – Endangered, bamboo-eating mammal from Himalayan forests

## What Was Built

### 1. Rate Limiter (`rate_limiter.py`)
A Python class `RateLimiter` implementing the token-bucket algorithm:
- Constructor takes `capacity` and `refill_per_second`
- `allow()` method returns `True` if a token is available, `False` otherwise
- Uses `time.time()` for precise timing and automatic token refill

### 2. Test Script (`test_rate_limiter.py`)
Comprehensive tests covering:
- Basic token consumption
- Bucket empty state
- Token refill over time
- Capacity limit enforcement

### 3. Animal Database (`animals.json`)
JSON file with one record per species containing:
- Common name
- Scientific name
- Family
- Habitat
- Behaviour
- Conservation status
- Reference

## Test Results
All tests passed successfully:
- ✓ Basic allow test passed
- ✓ Bucket empty test passed
- ✓ Refill test passed
- ✓ Capacity limit test passed

## Summary
Built a working token-bucket rate limiter with passing tests, and catalogued three endangered animal species into a structured JSON database.
