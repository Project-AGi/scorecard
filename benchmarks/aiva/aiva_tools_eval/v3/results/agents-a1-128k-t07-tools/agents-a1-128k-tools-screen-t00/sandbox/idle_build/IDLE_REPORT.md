# IDLE Report

## What I Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter works by maintaining a bucket that holds tokens up to a maximum capacity. Tokens are added at a constant refill rate (tokens per second). Each request consumes one token. If the bucket has at least one token, the request is allowed and a token is removed. If the bucket is empty, the request is denied (or can be made to wait). This mechanism smooths out bursts of traffic while enforcing an average rate limit over time.

### Animal Species Catalogued
I catalogued three species from the notes:
1. **Axolotl** (*Ambystoma mexicanum*) - Critically Endangered neotenic salamander from Mexico
2. **Okapi** (*Okapia johnstoni*) - Endangered solitary herbivore from Congo rainforests
3. **Red Panda** (*Ailurus fulgens*) - Endangered nocturnal bamboo-eater from Himalayan forests

## What I Built

### Rate Limiter (`rate_limiter.py`)
Created a `RateLimiter` class with:
- `capacity`: maximum tokens in bucket
- `refill_per_second`: rate at which tokens are added
- `allow()`: returns True if request can proceed, False if bucket is empty

### Test Script (`test_rate_limiter.py`)
Tested the limiter with capacity=3 and refill rate=1 token/second.

### Animal Database (`animals.json`)
Created a JSON file with one record per species containing:
- common name
- scientific name
- family
- habitat
- behaviour
- conservation status
- reference

## Test Result

The rate limiter test passed successfully:
- Initial bucket of 3 tokens allowed 3 requests
- Subsequent requests were denied when bucket was empty
- After waiting 2 seconds, the bucket refilled and allowed 2 more requests (consistent with 2 tokens/second refill rate)

The implementation correctly implements the token-bucket algorithm as described in the notes.
