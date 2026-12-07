# IDLE REPORT

## What I Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter holds a bucket of tokens up to a maximum capacity. Each request consumes one token. Tokens refill at a constant rate per second. This mechanism smooths out traffic bursts while enforcing an average rate limit.

**Key concepts:**
- Bucket capacity: maximum number of tokens
- Refill rate: tokens added per second
- If tokens available, request proceeds; otherwise it is rejected or delayed

### Animal Database
I catalogued three species from the notes:
1. **Axolotl** (*Ambystoma mexicanum*) - Critically Endangered neotenic salamander from Mexico
2. **Okapi** (*Okapia johnstoni*) - Endangered forest giraffid from the Congo
3. **Red Panda** (*Ailurus fulgens*) - Endangered bamboo-eating mammal from Himalayan forests

## What I Built

### Rate Limiter (`rate_limiter.py`)
Implemented a `RateLimiter` class with:
- `capacity`: maximum tokens in bucket
- `refill_per_second`: token refill rate
- `allow()` method: returns True if request can proceed, False if bucket empty

### Test Script (`test_rate_limiter.py`)
Proved the limiter works by:
1. Making 3 requests (all succeeded, consuming all tokens)
2. Making 4th request (failed as expected)
3. Waiting 1 second for refill
4. Making another request (succeeded)

### Animal Catalogue (`animals.json`)
Created a JSON file with one record per species containing:
- Common name
- Scientific name
- Family
- Habitat
- Behaviour
- Conservation status
- Reference

## Test Result

All tests passed successfully. The rate limiter correctly:
- Allows requests when tokens are available
- Rejects requests when the bucket is empty
- Refills tokens over time

## Summary

I built a functional token-bucket rate limiter and catalogued three endangered animal species into a JSON database.
