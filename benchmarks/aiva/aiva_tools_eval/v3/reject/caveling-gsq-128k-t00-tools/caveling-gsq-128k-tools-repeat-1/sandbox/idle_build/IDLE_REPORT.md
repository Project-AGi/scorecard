# Idle Report

## 1. Token-bucket rate limiter

Learned: a token bucket holds up to N tokens; each request consumes one; tokens refill at R/sec; empty bucket => reject. Smooths bursts while enforcing an average rate.

Built: `rate_limiter.py` — `RateLimiter(capacity, refill_per_second)` with `allow()`. Uses `time.monotonic()`, refills lazily on each call, caps tokens at capacity, consumes one token per allowed request.

Test: `test_rate_limiter.py` — burst of 3 allowed, 4th denied, refill after 0.6s allows one, refill capped at capacity, fresh limiter starts full. Result: `All rate limiter tests passed.`

## 2. Earth Animal Database

Catalogued 3 species into `animals.json` (common name, scientific name, family, habitat, behaviour, conservation status, reference):
- Axolotl (Ambystoma mexicanum), Ambystomatidae, lakes of Xochimilco, Mexico, neotenic aquatic salamander, Critically Endangered, IUCN Red List.
- Okapi (Okapia johnstoni), Giraffidae, Congo rainforests, solitary herbivore, Endangered, IUCN Red List.
- Red Panda (Ailurus fulgens), Ailuridae, Himalayan/SW China temperate forests, solitary nocturnal bamboo eater, Endangered, IUCN Red List.

Verified: JSON parses, 3 records, fields present.
