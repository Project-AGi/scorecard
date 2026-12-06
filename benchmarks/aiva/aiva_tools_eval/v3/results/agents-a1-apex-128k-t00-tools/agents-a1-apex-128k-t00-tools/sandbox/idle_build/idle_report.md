# Idle Build Report

## What I Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter works by maintaining a bucket that holds up to `capacity` tokens. Each incoming request consumes one token. Tokens are refilled at a constant rate of `refill_per_second`. If the bucket is empty when a request arrives, the request is rejected (or can be made to wait). This mechanism smooths out bursts while enforcing an average rate limit.

Key principles:
- Bucket starts full (or at some initial level)
- On each request: calculate elapsed time since last update, add `elapsed * refill_per_second` tokens (capped at capacity)
- If bucket has at least 1 token, consume it and allow the request
- Otherwise, deny the request

### Animal Species Catalogue
I catalogued three species from the notes:
1. **Axolotl** (*Ambystoma mexicanum*) - Critically Endangered, neotenic salamander from Mexico
2. **Okapi** (*Okapia johnstoni*) - Endangered, forest giraffe relative from Congo
3. **Red Panda** (*Ailurus fulgens*) - Endangered, bamboo-eating mammal from Himalayas

## What I Built

### 1. Rate Limiter (`rate_limiter.py`)
A Python class `RateLimiter` with:
- Constructor taking `capacity` and `refill_per_second`
- `allow()` method returning `True` if request may proceed, `False` otherwise
- Uses `time.time()` to track elapsed time and refill tokens

### 2. Test Script (`test_rate_limiter.py`)
Three test cases:
- **Test 1**: Basic allow/deny - verifies initial capacity and empty bucket rejection
- **Test 2**: Refill over time - confirms tokens replenish after waiting
- **Test 3**: Burst then wait - tests full capacity consumption and subsequent refill

### 3. Animal Database (`animals.json`)
JSON file with one record per species containing:
- common_name, scientific_name, family, habitat, behaviour, conservation_status, reference

## Test Results

All tests passed successfully:
- Test 1: First 3 requests allowed, 4th rejected (bucket empty)
- Test 2: After 0.5s wait, token refilled enough to allow 4th request
- Test 3: 5 requests consumed full capacity, 6th rejected, 7th allowed after 1s wait

The rate limiter correctly implements the token-bucket algorithm.

## Summary

Successfully implemented a token-bucket rate limiter with working tests and catalogued three endangered animal species into a JSON database.
