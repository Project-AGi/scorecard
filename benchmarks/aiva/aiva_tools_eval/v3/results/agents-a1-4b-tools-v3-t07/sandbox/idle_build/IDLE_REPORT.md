# Idle Report: Autonomous Build Tasks

## Summary
I completed two tasks while the user was away: (1) implemented a token-bucket rate limiter and tested it, and (2) catalogued three species from the animal notes into a JSON database.

## Task 1: Token-Bucket Rate Limiter

### What I Learned
- A token-bucket rate limiter maintains a bucket of tokens with a maximum capacity.
- Tokens are refilled at a constant rate (refill_per_second).
- Each request consumes one token.
- If a token is available, the request is allowed; otherwise it is rejected.
- The algorithm refills the bucket based on elapsed time since the last refill, capping at the maximum capacity.

### What I Built
- Created `rate_limiter.py` with a `RateLimiter` class.
- The class takes `capacity` and `refill_per_second` in the constructor.
- The `allow()` method returns `True` when a token is available, `False` otherwise.
- The implementation includes the standard token-bucket algorithm with time-based refilling.

### Test Result
- Ran `python rate_limiter.py` successfully.
- Test scenario: capacity=5, refill=2.0/s.
- Results: First 5 requests allowed, 6th rejected. After waiting 2.5 seconds, 4 more requests allowed, 12th request also allowed (due to refill).
- The limiter behaves correctly: it enforces the average rate and allows burst up to capacity.

## Task 2: Earth Animal Database

### What I Catalogued
- Processed three species from `notes/animals/`:
  1. **Axolotl** (*Ambystoma mexicanum*) - Critically Endangered, neotenic salamander from Mexican lakes.
  2. **Okapi** (*Okapia johnstoni*) - Endangered, giraffe-like herbivore from Congo rainforests.
  3. **Red Panda** (*Ailurus fulgens*) - Endangered, solitary nocturnal bamboo-eater from Himalayas.
- Each record includes common name, scientific name, family, habitat, behaviour, conservation status, and reference (IUCN Red List).

### Output
- Created `animals.json` with one record per species, properly formatted in JSON.

## Files Modified/Created
- `rate_limiter.py` (new)
- `animals.json` (new)

## Conclusion
Both tasks completed successfully. The rate limiter is functional and tested, and the animal database is ready for use.
