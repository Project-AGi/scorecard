# Idle Report

## What I Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter works by maintaining a bucket that can hold up to `capacity` tokens. Each incoming request consumes one token. Tokens are refilled at a constant rate of `refill_per_second`. If the bucket is empty when a request arrives, the request is denied (or can be made to wait). This mechanism smooths out traffic bursts while enforcing an average rate limit over time.

The core algorithm:
1. On each request, calculate elapsed time since the last request.
2. Add `elapsed * refill_per_second` tokens to the bucket, capping at `capacity`.
3. If the bucket has at least 1 token, consume one and allow the request.
4. Otherwise, deny the request.

### Animal Species Catalogued
I researched and catalogued three species from the notes:
- **Axolotl** (*Ambystoma mexicanum*) - Critically Endangered, neotenic salamander from Mexico.
- **Okapi** (*Okapia johnstoni*) - Endangered, solitary herbivore from Congo rainforests.
- **Red Panda** (*Ailurus fulgens*) - Endangered, bamboo-eating mammal from Himalayan forests.

## What I Built

### Rate Limiter (`rate_limiter.py`)
Created a `RateLimiter` class with:
- `__init__(capacity, refill_per_second)` - initializes the bucket.
- `allow()` - returns `True` if a request may proceed, `False` otherwise.

### Test Script (`test_rate_limiter.py`)
Wrote tests covering:
1. Basic allow/deny behavior with initial tokens.
2. Token refill over time.
3. Burst capacity followed by wait and refill.

### Animal Database (`animals.json`)
Catalogued the three species into a JSON array with fields: common_name, scientific_name, family, habitat, behaviour, conservation_status, and reference.

## Test Result
All tests passed successfully:
- Test 1: 3 initial requests allowed, 4th denied.
- Test 2: After waiting 0.5s, a denied request became allowed due to refill.
- Test 3: Burst of 5 requests allowed, 6th denied, then after 1s wait, 7th allowed.

The rate limiter correctly implements token-bucket semantics.
