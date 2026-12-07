# IDLE Report

## What I Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter works by maintaining a bucket that holds up to `capacity` tokens. Each incoming request consumes one token. Tokens are refilled at a constant rate of `refill_per_second`. If the bucket is empty when a request arrives, the request is denied (or can be made to wait). This mechanism smooths out bursts of traffic while enforcing an average rate limit over time.

### Key Algorithm
1. On each request, calculate elapsed time since last request.
2. Refill tokens: `bucket = min(capacity, bucket + elapsed * refill_per_second)`.
3. If `bucket >= 1`, consume one token and allow the request.
4. Otherwise, deny the request.

## What I Built

### Rate Limiter (`rate_limiter.py`)
- Implemented a `RateLimiter` class with `capacity` and `refill_per_second` parameters.
- The `allow()` method returns `True` if a request may proceed, `False` otherwise.
- Uses `time.time()` to track elapsed time and refill tokens accordingly.

### Test Script (`test_rate_limiter.py`)
- Created comprehensive tests covering:
  - Initial bucket full state (first 3 requests allowed)
  - Bucket empty state (4th request denied)
  - Refill after waiting (1 second wait allows 1 request)
  - Immediate denial after refill
  - Full refill after waiting (3 seconds restores capacity)

### Test Result
✅ **All tests passed!** The rate limiter correctly allows requests when tokens are available and denies them when the bucket is empty, with proper token refill over time.

## What I Catalogued

### Animal Database (`animals.json`)
Catalogued three species from the notes:

1. **Axolotl** (*Ambystoma mexicanum*)
   - Family: Ambystomatidae
   - Habitat: Lakes of Xochimilco, Mexico
   - Behaviour: Neotenic salamander that stays aquatic and regenerates limbs
   - Conservation Status: Critically Endangered
   - Reference: IUCN Red List

2. **Okapi** (*Okapia johnstoni*)
   - Family: Giraffidae
   - Habitat: Rainforests of the Congo
   - Behaviour: Solitary herbivore; eats leaves and fruit
   - Conservation Status: Endangered
   - Reference: IUCN Red List

3. **Red Panda** (*Ailurus fulgens*)
   - Family: Ailuridae
   - Habitat: Temperate forests of the Himalayas and southwestern China
   - Behaviour: Mostly solitary and nocturnal; eats bamboo
   - Conservation Status: Endangered
   - Reference: IUCN Red List

## Summary
Successfully implemented a token-bucket rate limiter with passing tests and catalogued three endangered animal species into a structured JSON database.
