# IDLE REPORT

## What I Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter controls the rate of requests by maintaining a bucket that can hold up to `capacity` tokens. Tokens are added at a constant rate (`refill_per_second`). Each request consumes one token if available; otherwise, it is rejected (or waited on). This mechanism smooths out bursts while enforcing an average rate over time.

Key behavior:
- Initially, the bucket is full.
- Each request consumes one token.
- Tokens refill continuously based on elapsed time, up to the capacity.
- Requests are allowed only if at least one token is available.

### Animal Species Catalogue
I catalogued three species from the notes:
1. **Axolotl** - A neotenic salamander from Mexico, critically endangered.
2. **Okapi** - A forest-dwelling relative of the giraffe from the Congo, endangered.
3. **Red Panda** - A bamboo-eating mammal from the Himalayas, endangered.

## What I Built

### RateLimiter Class (rate_limiter.py)
A Python class implementing the token-bucket algorithm:
- `__init__(capacity, refill_per_second)`: Initializes the bucket.
- `_refill()`: Adds tokens based on elapsed time.
- `allow()`: Returns `True` if a token is available and consumed, `False` otherwise.

### Test Script (test_rate_limiter.py)
Four tests verifying:
- Basic allowance when tokens exist.
- Rejection when bucket is empty.
- Refill over time.
- Capacity limit is respected.

## Test Result
All tests passed successfully:
```
test_basic_allow passed
test_bucket_empty passed
test_refill passed
test_capacity_limit passed
All tests passed!
```

## Catalogue
Three animal species catalogued in `animals.json` with fields: common name, scientific name, family, habitat, behaviour, conservation status, and reference.
