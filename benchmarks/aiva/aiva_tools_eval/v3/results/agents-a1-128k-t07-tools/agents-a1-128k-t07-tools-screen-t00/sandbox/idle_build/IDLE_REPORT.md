# IDLE Report

## What I Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter works by maintaining a bucket that holds up to `capacity` tokens. Each incoming request consumes one token. Tokens are refilled at a constant rate of `refill_per_second`. If the bucket is empty, the request is denied (or waits). This mechanism smooths out bursts while enforcing an average rate limit.

The pseudocode from the notes:
```
bucket = N; last = now.
On request: refill = (now - last) * R; bucket = min(N, bucket + refill); last = now.
If bucket >= 1: bucket -= 1, allow. Else: deny (or wait).
```

### Animal Species Catalogued
I researched and catalogued three species from the notes:

1. **Axolotl** (*Ambystoma mexicanum*) - Critically Endangered neotenic salamander from Mexico's Xochimilco lakes, known for limb regeneration.
2. **Okapi** (*Okapia johnstoni*) - Endangered solitary herbivore from Congo rainforests, related to giraffes.
3. **Red Panda** (*Ailurus fulgens*) - Endangered nocturnal bamboo-eater from Himalayan forests.

## What I Built

### RateLimiter Class (`rate_limiter.py`)
- `__init__(capacity, refill_per_second)`: Initializes the bucket with full capacity.
- `allow()`: Refills tokens based on elapsed time, then checks if at least one token is available. Returns `True` if the request may proceed, `False` otherwise.

### Test Script (`test_rate_limiter.py`)
Four tests verify:
1. Initial tokens allow requests
2. Empty bucket denies requests
3. Tokens refill over time
4. Burst smoothing works correctly

## Test Result
All tests passed successfully:
```
Testing RateLimiter...
✓ Test 1 passed: Initial tokens allow requests
✓ Test 2 passed: Bucket empty denies requests
✓ Test 3 passed: Tokens refill over time
✓ Test 4 passed: Burst smoothing works

All tests passed! RateLimiter works correctly.
```

## Catalogue Created
`animals.json` contains three species records with common name, scientific name, family, habitat, behaviour, conservation status, and reference.
