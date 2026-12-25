# IDLE Report

## What Was Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter works by maintaining a bucket that holds a maximum of `capacity` tokens. Each incoming request consumes one token. Tokens are replenished at a fixed rate of `refill_per_second` tokens per second. If the bucket is empty when a request arrives, the request is either delayed or rejected. This mechanism smooths out burst traffic while enforcing an average rate limit over time.

### Key Concepts
- **Capacity**: Maximum number of tokens the bucket can hold
- **Refill Rate**: How many tokens are added per second
- **Token Consumption**: Each request takes one token
- **Refill Logic**: Tokens are added based on elapsed time since last update, capped at capacity

## What Was Built

### `rate_limiter.py`
A Python class `RateLimiter` that implements the token-bucket algorithm:
- Constructor takes `capacity` and `refill_per_second` parameters
- `allow()` method returns `True` if a request may proceed, `False` if the bucket is empty
- Uses `time.time()` to track elapsed time and refill tokens appropriately

### `test_rate_limiter.py`
A test script that validates the rate limiter:
- Tests initial capacity (3 consecutive allows)
- Tests empty bucket rejection (4th request denied)
- Tests token refill after waiting
- Tests multiple refills and consumption

### `animals.json`
A JSON catalogue of three species from the notes:
1. **Axolotl** (*Ambystoma mexicanum*) - Critically Endangered
2. **Okapi** (*Okapia johnstoni*) - Endangered  
3. **Red Panda** (*Ailurus fulgens*) - Endangered

Each record includes common name, scientific name, family, habitat, behaviour, conservation status, and reference.

## Test Result
The rate limiter test passed successfully:
```
All tests passed!
```

The implementation correctly:
- Allows 3 consecutive requests (initial capacity)
- Rejects the 4th request (bucket empty)
- Refills tokens after waiting
- Handles multiple refill cycles correctly

## Summary
Built a working token-bucket rate limiter with tests, and catalogued three endangered species into `animals.json`.
