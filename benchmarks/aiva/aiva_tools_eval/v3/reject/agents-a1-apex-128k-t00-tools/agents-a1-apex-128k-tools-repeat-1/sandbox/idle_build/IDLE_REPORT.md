# IDLE REPORT

## What Was Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter works by maintaining a bucket of tokens up to a maximum capacity. Each incoming request consumes one token. Tokens are replenished at a fixed rate (tokens per second). If the bucket is empty when a request arrives, the request is either queued or rejected. This mechanism smooths out burst traffic while enforcing an average rate limit over time.

Key principles:
- **Capacity**: Maximum tokens the bucket can hold
- **Refill rate**: Tokens added per second
- **Token consumption**: Each request removes one token
- **Refill logic**: Tokens = min(capacity, current_tokens + elapsed_time * refill_rate)

### Animal Species Catalogued
Three species were catalogued from the notes:
1. **Axolotl** (*Ambystoma mexicanum*) - Critically Endangered
2. **Okapi** (*Okapia johnstoni*) - Endangered  
3. **Red Panda** (*Ailurus fulgens*) - Endangered

All three are notable for their unique adaptations and conservation challenges.

## What Was Built

### Rate Limiter Implementation
Created `rate_limiter.py` with a `RateLimiter` class that:
- Takes `capacity` and `refill_per_second` in the constructor
- Implements an `allow()` method that returns `True` when a token is available, `False` when the bucket is empty
- Uses `time.time()` to track the last refill and calculates token replenishment based on elapsed time
- Ensures tokens never exceed capacity

### Test Script
Created `test_rate_limiter.py` with comprehensive tests covering:
- Basic token consumption
- Bucket empty state
- Token refill over time
- Capacity limits
- High and low refill rates
- Input validation

## Test Results
All tests passed successfully:
```
✓ Basic allow test passed
✓ Bucket empty test passed
✓ Refill over time test passed
✓ Capacity limit test passed
✓ High refill rate test passed
✓ Low refill rate test passed
✓ Positive values test passed
✓ All tests passed!
```

## What Was Catalogued
Created `animals.json` with three species records, each containing:
- Common name
- Scientific name
- Family
- Habitat
- Behaviour
- Conservation status
- Reference

All data sourced from the notes in `notes/animals/`.

## Summary
Successfully implemented a token-bucket rate limiter with passing tests and catalogued three endangered species into a structured JSON file.
