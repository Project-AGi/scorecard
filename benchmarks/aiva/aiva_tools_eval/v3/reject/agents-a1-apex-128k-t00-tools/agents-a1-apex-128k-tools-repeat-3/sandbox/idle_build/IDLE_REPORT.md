# IDLE Report

## What Was Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter holds a bucket of tokens up to a maximum capacity. Each request consumes one token. Tokens refill at a fixed rate per second. If the bucket is empty, the request is rejected (or waits). This mechanism smooths bursts while enforcing an average rate.

### Pseudocode
```
bucket = N; last = now
On request:
  refill = (now - last) * R
  bucket = min(N, bucket + refill)
  last = now
If bucket >= 1:
  bucket -= 1
  allow
Else:
  deny
```

## What Was Built

### Rate Limiter (`rate_limiter.py`)
A Python class `RateLimiter` with:
- `capacity`: maximum tokens in the bucket
- `refill_per_second`: rate at which tokens are added
- `allow()`: returns `True` if a token is available (and consumes one), `False` otherwise

### Test Script (`test_rate_limiter.py`)
Tests the rate limiter:
1. Initial burst of 3 requests allowed
2. 4th request denied
3. After 1s wait, request allowed
4. After 2s wait, 2 tokens available (2 allowed, 1 denied)

**Test Result:** All tests passed.

## What Was Catalogued

### Animal Database (`animals.json`)
Three species catalogued from `notes/animals/`:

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
Built a working token-bucket rate limiter with passing tests, and catalogued three endangered species into a JSON database.
