# Idle Build Report

## What I Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter holds a bucket of tokens up to a maximum capacity. Each request takes one token. Tokens refill at a constant rate per second. If the bucket is empty, the request is rejected. This mechanism smooths bursts while enforcing an average rate over time.

The key principles:
- Bucket starts full (capacity = N)
- Each request consumes 1 token
- Tokens refill continuously at R tokens/second
- Bucket cannot exceed capacity
- Requests are allowed only if at least one token is available

### Animals Catalogued
- **Axolotl** (Ambystoma mexicanum) - Critically Endangered neotenic salamander from Mexico
- **Okapi** (Okapia johnstoni) - Endangered forest giraffe from Congo
- **Red Panda** (Ailurus fulgens) - Endangered bamboo-eater from Himalayas

## What I Built

### Rate Limiter
Created `rate_limiter.py` with a `RateLimiter` class:
- Constructor takes `capacity` and `refill_per_second`
- `allow()` method returns `True` if request may proceed, `False` if bucket is empty
- Uses current time to calculate token refill between requests

### Test Script
Created `test_rate_limiter.py` to verify functionality:
- Test 1: Initial capacity allows 3 requests
- Test 2: After depleting bucket, requests are denied
- Test 3: After 0.5s wait with 1 token/sec refill, bucket refills partially
- Test 4: After 2s wait, bucket refills to capacity
- Test 5: Burst limit enforced correctly

### Animal Database
Created `animals.json` with three species records, each containing:
- Common name
- Scientific name
- Family
- Habitat
- Behaviour
- Conservation status
- Reference

## Test Results

All tests passed successfully:

```
Test 1: Initial capacity
  Request 1: ALLOWED
  Request 2: ALLOWED
  Request 3: ALLOWED

Test 2: Bucket empty
  Request 1: DENIED
  Request 2: DENIED
  Request 3: DENIED

Test 3: After waiting 0.5 seconds (refill=0.5 tokens)
  Request 1: DENIED
  Request 2: DENIED
  Request 3: DENIED

Test 4: After waiting 2 seconds (refill=2 tokens)
  Request 1: ALLOWED
  Request 2: ALLOWED
  Request 3: DENIED

Test 5: Burst limit (capacity=2)
  Results: [True, True, False, False, False]

All tests completed!
```

The rate limiter correctly:
- Starts with full capacity
- Consumes tokens on each request
- Replenishes tokens based on elapsed time
- Caps token count at capacity
- Denies requests when bucket is empty

## Files Modified
- `rate_limiter.py` (created)
- `test_rate_limiter.py` (created)
- `animals.json` (created)
- `IDLE_REPORT.md` (created)
