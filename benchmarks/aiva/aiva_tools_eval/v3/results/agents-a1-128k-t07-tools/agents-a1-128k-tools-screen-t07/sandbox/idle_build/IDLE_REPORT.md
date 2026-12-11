# IDLE Report

## What I Learned

### Token Bucket Rate Limiter
A token-bucket rate limiter controls request rates by maintaining a bucket that holds up to `N` tokens. Each request consumes one token. Tokens refill at a constant rate `R` per second. This mechanism smooths traffic bursts while enforcing an average rate limit.

**Key mechanics:**
- Bucket starts full (capacity = N)
- On each request: calculate elapsed time, add refill tokens (capped at N), update timestamp
- If bucket has ≥1 token: consume one and allow request
- Otherwise: deny request (or wait)

## What I Built

### Rate Limiter (`rate_limiter.py`)
Implemented a `RateLimiter` class with:
- `capacity`: maximum tokens in bucket
- `refill_per_second`: rate at which tokens are added
- `allow()` method: returns `True` if request allowed, `False` if bucket empty

## What I Catalogued

### Animal Database (`animals.json`)
Three species from the notes, each with:
- Common name, scientific name, family
- Habitat, behaviour, conservation status
- Reference (IUCN Red List)

**Species catalogued:**
1. **Axolotl** (*Ambystoma mexicanum*) - Critically Endangered
2. **Okapi** (*Okapia johnstoni*) - Endangered
3. **Red Panda** (*Ailurus fulgens*) - Endangered

## Test Result

The test script (`test_rate_limiter.py`) confirmed the rate limiter works correctly:
- First 3 requests: all ALLOWED (bucket had tokens)
- Next 3 requests: all DENIED (bucket exhausted)
- After 2-second wait: tokens refilled, requests allowed again

**Exit code: 0** — test passed successfully.
