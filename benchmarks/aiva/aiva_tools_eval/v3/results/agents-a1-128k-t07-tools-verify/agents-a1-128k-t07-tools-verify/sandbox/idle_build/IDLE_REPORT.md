# IDLE REPORT

## What I Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter works by maintaining a bucket that can hold up to `capacity` tokens. Tokens are added at a constant rate (`refill_per_second`). Each request consumes one token. If the bucket has at least one token, the request is allowed; otherwise it is rejected (or waits). This mechanism smooths out bursts while enforcing an average rate limit.

### Animal Species
- **Axolotl** (*Ambystoma mexicanum*): A neotenic salamander that remains aquatic and can regenerate limbs. Critically Endangered.
- **Okapi** (*Okapia johnstoni*): A solitary herbivore related to giraffes, found in Congo rainforests. Endangered.
- **Red Panda** (*Ailurus fulgens*): A nocturnal, bamboo-eating animal from Himalayan forests. Endangered.

## What I Built

### Rate Limiter
Created `rate_limiter.py` with a `RateLimiter` class that implements the token-bucket algorithm. The `allow()` method returns `True` if a token is available, `False` otherwise.

### Test Script
Created `test_rate_limiter.py` to verify the limiter works correctly. Tests include:
- Initial burst allowing requests up to capacity
- Denial when bucket is empty
- Refill after waiting
- Partial refill after partial wait

## Catalogue

### Animals Database
Created `animals.json` with three species records, each containing:
- Common name
- Scientific name
- Family
- Habitat
- Behaviour
- Conservation status
- Reference

## Test Result

All tests passed successfully. The rate limiter correctly:
1. Allows initial requests until bucket is empty
2. Denies requests when bucket is empty
3. Refills tokens over time based on elapsed time
4. Handles burst patterns and partial refills

## Summary

The token-bucket rate limiter effectively smooths request bursts while enforcing an average rate, and the animal database has been seeded with three endangered species from the notes.
