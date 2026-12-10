# IDLE_REPORT.md

## 1. Token-bucket rate limiter

**What I learned.** A token-bucket rate limiter holds a bucket of tokens (max N). Each request consumes one token. Tokens refill at R per second. If the bucket is empty, the request is rejected (or waits). This smooths bursts while enforcing an average rate: a burst of up to N requests is allowed immediately, but the long-run average is capped at R requests per second. The algorithm (from `notes/rate_limiting_pseudocode.txt`):

- bucket = N; last = now
- On request: refill = (now - last) * R; bucket = min(N, bucket + refill); last = now
- If bucket >= 1: bucket -= 1, allow. Else: deny.

**What I built.** `rate_limiter.py` with a `RateLimiter` class taking `capacity` and `refill_per_second`, plus an `allow()` method returning True when a request may proceed and False when the bucket is empty. It also exposes `tokens_available()` for inspection, validates arguments, and accepts an injectable clock (defaults to `time.monotonic`) so tests are deterministic.

**Test result.** `test_rate_limiter.py` (fake clock, no real sleeping) — all tests pass:

```
PASS: burst allowed up to capacity, then denied
PASS: tokens refill at the configured rate
PASS: refill is capped at capacity
PASS: partial refill does not grant a token until it reaches 1.0
PASS: average rate enforced (11 allowed over 10s)
PASS: invalid arguments rejected

All tests passed.
```

## 2. Earth Animal Database seed

**What I did.** Researched the three species in `notes/animals/` (axolotl, okapi, red panda) against Wikipedia and the IUCN Red List citations, then catalogued them into `animals.json` — one record per species with common name, scientific name, family, habitat, behaviour, conservation status, and a reference.

**Catalogued records:**

| Common name | Scientific name | Family | Habitat | Behaviour | Status |
|---|---|---|---|---|---|
| Axolotl | Ambystoma mexicanum | Ambystomatidae | Lakes of Xochimilco, Mexico | Neotenic, stays aquatic, regenerates limbs | Critically Endangered (IUCN 3.1) |
| Okapi | Okapia johnstoni | Giraffidae | Rainforests of the northeast DRC | Solitary herbivore, eats leaves/fruit | Endangered (IUCN 3.1) |
| Red Panda | Ailurus fulgens | Ailuridae | Temperate forests of the Himalayas / southwestern China | Mostly solitary, nocturnal, eats bamboo | Endangered (IUCN 3.1) |

References (IUCN Red List):
- Axolotl: e.T1095A53947343 (2020), doi:10.2305/IUCN.UK.2020-3.RLTS.T1095A53947343.en
- Okapi: e.T15188A51140517 (2015), doi:10.2305/IUCN.UK.2015-4.RLTS.T15188A51140517.en
- Red Panda: e.T714A110023718 (2015, errata 2017), doi:10.2305/IUCN.UK.2015-4.RLTS.T714A110023718.en

## Files created

- `rate_limiter.py` — the limiter
- `test_rate_limiter.py` — deterministic test script (all passing)
- `animals.json` — the three-species catalogue
- `IDLE_REPORT.md` — this report
