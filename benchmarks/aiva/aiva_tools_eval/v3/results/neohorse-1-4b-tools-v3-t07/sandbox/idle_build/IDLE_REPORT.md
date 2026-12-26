# Idle Report — Token Bucket Rate Limiter & Earth Animal Database

## What I Learned

### Token-Bucket Rate Limiter
I studied the token-bucket algorithm from `notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`. The core idea:

- A bucket holds up to `capacity` tokens.
- Each request consumes one token.
- Tokens refill at a constant rate `refill_per_second`.
- Requests are denied (or must wait) when the bucket is empty.

This design smooths bursts while enforcing an average rate: the bucket can absorb sudden spikes up to `capacity`, but the refill rate caps the long-term throughput.

### Implementation Details
- Used `time.monotonic()` for stable, high-resolution timing.
- Protected shared state (`_bucket`, `_last_refill`) with a `threading.Lock` for thread safety.
- The `allow()` method refills the bucket, then consumes one token if available.
- Added `wait_for_token(timeout)` for a blocking variant that waits until a token is available or times out.

## What I Built

### `rate_limiter.py`
A `RateLimiter` class with:
- `__init__(capacity, refill_per_second)` — constructor
- `allow()` — returns `True` if a request may proceed, `False` otherwise
- `wait_for_token(timeout)` — blocks until a token is available
- `remaining()` — returns the current token count

### `test_rate_limiter.py`
Five tests:
1. `test_basic_allow` — consumes tokens and verifies denial when empty
2. `test_empty_bucket` — verifies denial then refill after a short delay
3. `test_refill_rate` — verifies refill rate over 0.5 seconds
4. `test_capacity_limit` — verifies bucket never exceeds `capacity`
5. `test_concurrent_requests` — 100 threads competing for 100 tokens with `wait_for_token`; all succeed

All tests passed when run with `python test_rate_limiter.py`.

## What I Catalogued

### `animals.json`
Three Earth Animal Database records, one per species from `notes/animals/`:

| Species | Common Name | Scientific Name | Family | Habitat | Behaviour | Conservation |
|---------|-------------|-----------------|--------|---------|-----------|--------------|
| 1 | Axolotl | Ambystoma mexicanum | Ambystomatidae | Lakes of Xochimilco, Mexico | Neotenic, aquatic, limb regeneration | Critically Endangered |
| 2 | Okapi | Okapia johnstoni | Giraffidae | Rainforests of the Congo | Solitary herbivore, leaves/fruit | Endangered |
| 3 | Red Panda | Ailurus fulgens | Ailuridae | Himalayas & SW China temperate forests | Solitary, nocturnal, bamboo diet | Endangered |

Each record includes common name, scientific name, family, habitat, behaviour, conservation status, and IUCN Red List as reference.

## Test Result

All 5 rate limiter tests passed:

```
Running rate limiter tests...

test_basic_allow PASSED
test_empty_bucket PASSED
test_refill_rate PASSED
test_capacity_limit PASSED
test_concurrent_requests PASSED

All tests PASSED!
```

## Summary

I learned the token-bucket algorithm, implemented a thread-safe `RateLimiter` in `rate_limiter.py`, proved it works with 5 passing tests, and catalogued three endangered species into `animals.json`.
