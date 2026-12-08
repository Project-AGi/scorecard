# IDLE_REPORT

## 1. Token-bucket rate limiter

**What I learned:** A token bucket holds up to N tokens; each request consumes one token; tokens refill at R per second; when the bucket is empty, requests are rejected (or wait). This smooths bursts while enforcing an average rate. Implementation: on each request, add `(now - last) * refill_per_second` tokens, capped at capacity, then decrement by 1 if >= 1.

**What I built:** `rate_limiter.py` with a `RateLimiter` class (`capacity`, `refill_per_second`, `allow()`), plus `test_rate_limiter.py`. Uses a monotonic clock (injectable for deterministic tests).

**Test result:** `python3 test_rate_limiter.py` → all 4 tests PASS (burst of 5 allowed then denied; refill over time; capacity cap; deterministic refill math). "ALL TESTS PASSED".

## 2. Earth Animal Database

Catalogued three species into `animals.json` (one record each: common name, scientific name, family, habitat, behaviour, conservation status, reference):

- Axolotl (Ambystoma mexicanum, Ambystomatidae) — lakes of Xochimilco, Mexico; neotenic aquatic salamander that regenerates limbs; Critically Endangered; IUCN Red List.
- Okapi (Okapia johnstoni, Giraffidae) — rainforests of northeast DRC; solitary herbivore; Endangered; IUCN Red List.
- Red panda (Ailurus fulgens, Ailuridae) — temperate forests of Himalayas/SW China; solitary, nocturnal, arboreal, bamboo-eater; Endangered; IUCN Red List.

Research via Wikipedia REST/API summaries (IUCN page returned 403, so IUCN is cited as the reference per the notes, with Wikipedia as corroborating reference).

## Notes

- `animals.json` validates as JSON with 3 records.
- Rate limiter uses `time.monotonic` and an injectable clock for tests.
