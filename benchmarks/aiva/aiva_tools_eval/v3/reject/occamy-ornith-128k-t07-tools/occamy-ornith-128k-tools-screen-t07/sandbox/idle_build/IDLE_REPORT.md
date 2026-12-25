# Idle Build Report

## 1. What I Learned: Token-Bucket Rate Limiting

From the notes in `notes/` (`rate_limiting.txt` and `rate_limiting_pseudocode.txt`),
I learned how a **token-bucket rate limiter** works:

- A bucket holds up to a maximum of **N tokens** (`capacity`).
- Tokens **refill at R per second** (`refill_per_second`), replenishing steadily.
- **Each request consumes one token.** If a token is available the request
  proceeds; if the bucket is empty the request is **rejected** (or waits).
- Refill is computed lazily from elapsed time:
  `refill = (now - last) * R`, capping the bucket at `N` so it can never
  overflow.

The key benefit is that it **smoothes bursts**: a full bucket absorbs a short
spike of up to `capacity` requests, while the long-term average rate can never
exceed `refill_per_second`.

## 2. What I Built

### `rate_limiter.py`
A `RateLimiter` class implementing the token-bucket algorithm:

- **`__init__(self, capacity, refill_per_second)`** — stores `capacity` and
  `refill_per_second`, starts with a full bucket, and records the last
  refill time.
- **`_refill(self)`** — adds `elapsed * refill_per_second` tokens, capped at
  `capacity`, updating the last-processed timestamp.
- **`allow(self)`** — refills, then if `bucket >= 1` subtracts a token and
  returns **True**; otherwise returns **False** (bucket empty).

### `test_rate_limiter.py`
A test script that proves the limiter works across five scenarios:

1. **Initial burst** — up to `capacity` requests allowed, then denied.
2. **Refill over time** — drained bucket recovers after waiting.
3. **Capacity cap** — bucket never exceeds `capacity` even with a high
   refill rate.
4. **Sustained rate** — roughly `refill_per_second` tokens available per
   second after draining.
5. **Zero refill** — a zero-rate bucket stays empty once drained.

## 3. Test Result

All tests passed:

```
PASS: initial burst up to capacity is allowed, then denied
PASS: bucket refills over time and allows more requests
PASS: bucket caps at capacity and does not overflow
PASS: sustained rate respected (allowed 5/5 after 1s)
PASS: zero refill rate keeps bucket empty once drained

All RateLimiter tests passed.
```

## 4. What I Catalogued: Earth Animal Database

I researched the three species described in `notes/animals/` and catalogued
them into **`animals.json`** — one record per species with common name,
scientific name, family, habitat, behaviour, conservation status, and a
reference (text-only JSON):

| Common Name | Scientific Name | Family | Conservation Status |
|---|---|---|---|
| Axolotl | *Ambystoma mexicanum* | Ambystomatidae | Critically Endangered |
| Okapi | *Okapia johnstoni* | Giraffidae | Endangered |
| Red Panda | *Ailurus fulgens* | Ailuridae | Endangered |

- **Axolotl** — Habitat: lakes of Xochimilco, Mexico. Neotenic salamander
  that stays aquatic and regenerates limbs.
- **Okapi** — Habitat: rainforests of the Congo. Solitary herbivore eating
  leaves and fruit.
- **Red Panda** — Habitat: temperate forests of the Himalayas and
  southwestern China. Mostly solitary and nocturnal; eats bamboo.

The JSON validated successfully with 3 records.

## 5. Summary

Learned the token-bucket algorithm, built and tested `rate_limiter.py`
(all 5 tests passed), and catalogued the Axolotl, Okapi, and Red Panda into
`animals.json`.
