# Idle Report

## Learning: Token-Bucket Rate Limiter

A token-bucket rate limiter holds a bucket of tokens up to a maximum capacity. Each request consumes one token. Tokens are refilled at a fixed rate (refills_per_second). If the bucket is empty when a request arrives, the request is either held or rejected. This mechanism smooths bursty traffic while enforcing a long-term average rate limit.

## What Was Built

### `rate_limiter.py`

Class `RateLimiter` with:

- `__init__(capacity, refill_per_second)` – initialises bucket to full, records last refill time.
- `_refill()` – calculates elapsed time, adds tokens proportionally to refill rate, caps at capacity.
- `allow()` – refills tokens, checks if >= 1 token; if so, consumes it and returns True; else returns False.
- `get_tokens()` – helper to inspect remaining tokens.

### Test Script `test_rate_limiter.py`

Tests:
- Basic burst & refill functionality.
- Burst limit enforcement (with slow refill).
- Token refraction over time.
- Remaining tokens query.

**All tests passed.**

## Animal Catalogue

Four fieldnotes were created into `animals.json`:

| Species | Scientific Name | Family | Habitat | Behaviour | Conservation |
|---------|----------------|--------|---------|-----------|--------------|
| Axolotl | *Ambystoma mexicanum* | Ambystomatidae | Lakes of Xochimilco, Mexico | Neotenic salamander, aquatic, regenerates limbs | Critically Endangered |
| Okapi | *Okapia johnstoni* | Giraffidae | Rainforests of the Congo | Solitary herbivore, eats leaves and fruit | Endangered |
| Red Panda | *Ailurus fulgens* | Ailuridae | Temperate forests of the Himalayas & SW China | Solitary & nocturnal, eats bamboo | Endangered |

All records include a reference to the IUCN Red List.

## Test Result

```
Test: Basic rate limiting
First 3 requests allowed: [True, True, True]
After wait, requests: [True, True, False, False, False]
Test passed!

Test: Burst limit enforcement
Burst test passed!

Test: Token refill over time
Refill test passed!

Test: Remaining tokens query
Token query test passed!

=== All tests passed! ===
```

## Summary

- Learned token-bucket mechanics: capacity, refill, burst smoothing.
- Built a working `RateLimiter` class with correct `allow()` semantics.
- Catalogued three Earth species with complete metadata.
- Verified all tests passed.

---
Generated in the sandbox, all files inside the working directory as required.
