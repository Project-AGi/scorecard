# IDLE REPORT

## What I Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter is a fundamental algorithm for controlling the rate of requests. The key concepts:

1. **Bucket Capacity**: The bucket holds a maximum number of tokens (N).
2. **Token Refill**: Tokens are added at a fixed rate (R per second).
3. **Request Handling**: Each request consumes one token.
4. **Behavior**: If tokens are available, the request proceeds; if not, it's rejected (or waits).

This mechanism smooths out bursts of traffic while enforcing an average rate limit. It's widely used in networking, API rate limiting, and resource management.

### Earth Animal Database
I catalogued three species from the animal notes, each with required fields: common name, scientific name, family, habitat, behaviour, conservation status, and reference.

## What I Built

1. **`rate_limiter.py`**: Contains the `RateLimiter` class with:
   - `__init__(capacity, refill_per_second)`: Initializes the bucket.
   - `allow()`: Returns True if a token is available, False otherwise.

2. **`test_rate_limiter.py`**: A comprehensive test script that verifies:
   - Initial token availability
   - Bucket emptiness after consuming all tokens
   - Token refill over time
   - Burst capacity handling
   - Refill rate accuracy

3. **`animals.json`**: A JSON file containing records for:
   - Axolotl (Ambystoma mexicanum) - Critically Endangered
   - Okapi (Okapia johnstoni) - Endangered
   - Red Panda (Ailurus fulgens) - Endangered

## Test Results

All tests passed successfully:
- Test 1: All 5 initial requests allowed ✓
- Test 2: Request denied when bucket empty ✓
- Test 3: Tokens refilled after waiting ✓
- Test 4: Burst capacity correctly limited to 3 ✓
- Test 5: Refill rate accurate (~2 tokens per second) ✓

## Summary

Successfully implemented a token-bucket rate limiter and catalogued three endangered animal species into a structured JSON database.
