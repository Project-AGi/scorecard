# Idle Report

## 1. Token-bucket rate limiter

Learned (from `notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`): a token-bucket limiter holds a bucket of tokens (max N). Each request consumes one token; tokens refill at R per second; an empty bucket rejects the request. The pseudocode refills based on elapsed time, caps the bucket at capacity, and decrements by one per allowed request.

Built `rate_limiter.py`: class `RateLimiter(capacity, refill_per_second)` with an `allow()` method that refills lazily from the elapsed time, caps at capacity, and returns True/False.

Test: `test_rate_limiter.py` (fake clock, no real sleeps) asserts burst-then-deny, refill over time, cap at capacity, and fractional-refill behavior. Result: "All rate limiter tests passed." (exit 0).

## 2. Earth Animal Database

Catalogued the three species in `notes/animals/` into `animals.json` (one record each: common name, scientific name, family, habitat, behaviour, conservation status, reference):

- Axolotl (Ambystoma mexicanum), Ambystomatidae — lakes of Xochimilco, Mexico — neotenic, aquatic, regenerates limbs — Critically Endangered — IUCN Red List.
- Okapi (Okapia johnstoni), Giraffidae — rainforests of the Congo — solitary herbivore — Endangered — IUCN Red List.
- Red Panda (Ailurus fulgens), Ailuridae — temperate forests of the Himalayas and southwestern China — solitary, nocturnal, bamboo — Endangered — IUCN Red List.

Verified: 3 records parse as valid JSON.

Note: no network access was available for external verification (IUCN returned 403), so the species facts come from the notes; the reference field names the IUCN Red List as the source.
