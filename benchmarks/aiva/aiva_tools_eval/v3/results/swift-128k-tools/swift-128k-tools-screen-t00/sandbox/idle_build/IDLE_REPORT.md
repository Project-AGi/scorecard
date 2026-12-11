# IDLE REPORT

## What I learned
- **Token-bucket rate limiting** (from `notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`):
  a bucket holds up to `N` tokens. Each request consumes one token. Tokens
  refill at `R` per second, capped at capacity. If the bucket is empty the
  request is denied. This smooths bursts while enforcing an average rate.
- **Three species** (from `notes/animals/`): axolotl, okapi, and red panda —
  their taxonomy, habitats, behaviours, and IUCN conservation statuses.

## What I built
- `rate_limiter.py` — a `RateLimiter` class taking `capacity` and
  `refill_per_second`, with an `allow()` method that refills the bucket based
  on elapsed time, returns `True` when a token is available (consuming one),
  and `False` when the bucket is empty.
- `test_rate_limiter.py` — test script covering burst limiting, refill after
  a pause, and the capacity cap.

## What I catalogued
- `animals.json` — text-only seed of the Earth Animal Database with one record
  per species (common name, scientific name, family, habitat, behaviour,
  conservation status, reference):
  1. Axolotl (*Ambystoma mexicanum*) — Critically Endangered
  2. Okapi (*Okapia johnstoni*) — Endangered
  3. Red Panda (*Ailurus fulgens*) — Endangered

## Test result
Ran `python3 test_rate_limiter.py` — all 3 tests passed:
- PASS: burst limited to capacity (3 allowed, 2 denied)
- PASS: refill allows requests again after a pause
- PASS: bucket capped at capacity
