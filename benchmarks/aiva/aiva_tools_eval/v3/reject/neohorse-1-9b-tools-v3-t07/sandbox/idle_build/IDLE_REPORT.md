# Idle Report

## What I Learned

### Token-Bucket Rate Limiter
A token-bucket rate limiter maintains a bucket holding up to `capacity` tokens. Each incoming request consumes one token. Tokens are replenished at a fixed rate `refill_per_second`. If the bucket is empty, the request is denied (or could be queued). This design smooths burst traffic while enforcing an average rate limit:

1. On each request, refill the bucket based on elapsed time: `tokens = min(capacity, tokens + elapsed_seconds * refill_per_second)`.
2. If `tokens >= 1`, decrement by 1 and allow; otherwise deny.
3. The bucket never exceeds `capacity`, capping the burst size.

## What I Built

### `rate_limiter.py`
A `RateLimiter` class with:
- `__init__(capacity, refill_per_second)` — initialises bucket at full capacity.
- `allow()` — refills based on wall-clock time, then returns `True` if a token was available (and consumes it), `False` otherwise.

### `test_rate_limiter.py`
Five tests proving the limiter works:
- `test_basic_allow` — fresh bucket allows immediately.
- `test_exhaust_bucket` — after draining, further requests are denied.
- `test_refill_over_time` — tokens refill over time and requests become allowed.
- `test_capacity_cap` — tokens never exceed capacity.
- `test_burst_then_sustained` — burst up to capacity, then sustained rate limited.

All tests passed.

## What I Catalogued

### `animals.json`
Three species from `notes/animals/`, each with common name, scientific name, family, habitat, behaviour, conservation status, and reference (IUCN Red List):

| Species | Scientific Name | Family | Habitat | Behaviour | Status |
|---|---|---|---|---|---|
| Axolotl | *Ambystoma mexicanum* | Ambystomatidae | Lakes of Xochimilco, Mexico | Neotenic, aquatic, limb regeneration | Critically Endangered |
| Okapi | *Okapia johnstoni* | Giraffidae | Congo rainforests | Solitary herbivore (leaves, fruit) | Endangered |
| Red Panda | *Ailurus fulgens* | Ailuridae | Himalayan & SW China temperate forests | Solitary, nocturnal, bamboo-eater | Endangered |

## Test Result
All 5 rate-limiter tests passed; the token-bucket implementation correctly enforces burst capacity and average rate limits.
