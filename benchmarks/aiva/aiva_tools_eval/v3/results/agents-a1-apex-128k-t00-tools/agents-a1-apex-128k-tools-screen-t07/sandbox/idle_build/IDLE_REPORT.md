# IDLE Report

## What I Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter controls the rate of requests by maintaining a bucket of tokens. The bucket has a maximum capacity and refills at a fixed rate (tokens per second). Each request consumes one token. If the bucket is empty, the request is either delayed or rejected. This mechanism smooths out bursts while enforcing an average rate limit.

Key concepts:
- **Capacity**: Maximum tokens the bucket can hold
- **Refill rate**: How many tokens are added per second
- **Token consumption**: Each request takes one token
- **Refill logic**: Tokens are added based on elapsed time since last refill, capped at capacity

### Animal Species Catalogued
Three notable species from the notes:

1. **Axolotl** (*Ambystoma mexicanum*) – Critically Endangered, neotenic salamander from Mexico
2. **Okapi** (*Okapia johnstoni*) – Endangered, solitary herbivore from Congo rainforest
3. **Red Panda** (*Ailurus fulgens*) – Endangered, bamboo-eating mammal from Himalayan forests

All three are on the IUCN Red List, with two being Endangered and one Critically Endangered.

## What Was Built

### 1. Rate Limiter (`rate_limiter.py`)
A Python class `RateLimiter` implementing the token-bucket algorithm:
- `__init__(capacity, refill_per_second)`: Initializes the bucket
- `allow()`: Returns `True` if a token is available (and consumes it), `False` otherwise
- Uses `time.monotonic()` for timing to ensure accurate refill calculations

### 2. Test Script (`test_rate_limiter.py`)
Comprehensive tests covering:
- Initial token availability
- Empty bucket rejection
- Token refill over time
- Capacity cap enforcement
- Refill rate accuracy

### 3. Animal Database (`animals.json`)
A JSON array with one record per species containing:
- Common name
- Scientific name
- Family
- Habitat
- Behaviour
- Conservation status
- Reference

## Test Results
All tests passed successfully:
- ✓ Initial allow test passed
- ✓ Empty bucket test passed
- ✓ Refill test passed
- ✓ Capacity limit test passed
- ✓ Refill rate test passed

## Summary
The token-bucket rate limiter works correctly, smoothly smoothing bursts while enforcing average rates. The animal database has been populated with three endangered species from the notes, all sourced from the IUCN Red List.
