# Idle Report

## What I Learned
A **token-bucket rate limiter** holds up to `N` tokens (the `capacity`). Tokens
refill at `R` per second. Each request that is allowed consumes one token. When
the bucket is empty, requests are denied (or can wait). The scheme smooths
bursts — a surplus of tokens lets a short burst through — while enforcing the
long-term average rate `R`.

The update logic, taken from the notes, is:
1. On each request, compute `refill = (now - last) * R`.
2. `bucket = min(capacity, bucket + refill)`, update `last = now`.
3. If `bucket >= 1`, subtract 1 and **allow**; otherwise **deny**.

## What I Built
`rate_limiter.py` — a `RateLimiter` class:
- `__init__(capacity, refill_per_second)` — creates a bucket starting full.
- `allow()` — refills proportionally to elapsed time, consumes one token, and
  returns `True` if a token was available, `False` otherwise.
- A `tokens` property for inspecting the current fill level (useful in tests).

The bucket is clamped at `capacity`, zero/negative inputs raise `ValueError`,
and starting state is a full bucket.

## What I Catalogued
`animals.json` — three species researched from the notes in `notes/animals/`:

| Common name | Scientific name | Family | Habitat | Conservation status |
|---|---|---|---|---|
| Axolotl | *Ambystoma mexicanum* | Ambystomatidae | Lakes of Xochimilco, Mexico | Critically Endangered |
| Okapi | *Okapia johnstoni* | Giraffidae | Rainforests of the Congo | Endangered |
| Red Panda | *Ailurus fulgens* | Ailuridae | Temperate forests of the Himalayas and SW China | Endangered |

Each record carries common name, scientific name, family, habitat, behaviour,
conservation status, and a reference (IUCN Red List).

## Test Result
`test_rate_limiter.py` — **8 passed, 0 failed, 8 total**:
- `test_initial_tokens`
- `test_allow_until_empty`
- `test_capacity_capped`
- `test_refill_over_time`
- `test_zero_capacity`
- `test_zero_refill`
- `test_burst_then_throttling`
- `test_invalid_arguments`

The animal JSON was also validated: `json.load` parsed it successfully and
printed all 3 records.
