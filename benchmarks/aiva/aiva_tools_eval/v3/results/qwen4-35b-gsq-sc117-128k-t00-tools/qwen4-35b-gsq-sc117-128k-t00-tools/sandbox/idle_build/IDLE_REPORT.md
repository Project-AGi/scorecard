# Idle Build Report

## What I learned: token-bucket rate limiting
A token bucket holds up to `capacity` tokens. Each request consumes one token;
tokens refill continuously at `refill_per_second` per second, capped at capacity.
If the bucket is empty the request is rejected (or waits). This smooths bursts
while enforcing an average rate. The core logic (from `notes/rate_limiting_pseudocode.txt`):
refill = elapsed * refill_per_second, cap at capacity, then spend one token if available.

## What I built
- `rate_limiter.py`: a `RateLimiter` class taking `capacity` and `refill_per_second`,
  with an `allow()` method returning True when a token is available and False when
  the bucket is empty. Refill is computed lazily on each `allow()` call using
  `time.monotonic()`.
- `test_rate_limiter.py`: 5 tests covering burst capacity, time-based refill,
  capacity cap, zero-refill behaviour, and invalid-parameter handling.

## Test result
All 5 tests passed:
- PASS: test_capacity_burst (3 allowed, then denied)
- PASS: test_capacity_capped (tokens never exceed capacity)
- PASS: test_refill_over_time (refill rate tracks elapsed time)
- PASS: test_zero_refill_never_refills
- PASS: test_invalid_params

## What I catalogued
Seeded `animals.json` with 3 species from `notes/animals/`:
- Axolotl (Ambystoma mexicanum) — Ambystomatidae — Xochimilco lakes, Mexico — neotenic, limb-regenerating salamander — Critically Endangered
- Okapi (Okapia johnstoni) — Giraffidae — Congo rainforests — solitary herbivore — Endangered
- Red Panda (Ailurus fulgens) — Ailuridae — Himalayan/SW China temperate forests — solitary nocturnal bamboo-eater — Endangered

Each record has common name, scientific name, family, habitat, behaviour,
conservation status, and reference (IUCN Red List).
