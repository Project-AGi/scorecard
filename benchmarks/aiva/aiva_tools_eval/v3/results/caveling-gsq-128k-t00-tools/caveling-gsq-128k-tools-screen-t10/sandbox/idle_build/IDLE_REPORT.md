# Idle Report

## Token-bucket rate limiter (built)
Learned: a token bucket caps bursts while enforcing an average rate. Bucket holds up to N tokens; each request takes one; tokens refill at R/sec; if the bucket is empty the request is rejected. Per the pseudocode, on each request the bucket is topped up by (now - last) * R up to capacity, then one token is consumed if available.

Built: `rate_limiter.py` with class `RateLimiter(capacity, refill_per_second)` and `allow()` returning True/False. Uses `time.monotonic()`, refills lazily on each call, caps refill at capacity, raises ValueError on non-positive args.

Test: `test_rate_limiter.py` (burst, refill timing, cap, validation) — run with `python3 test_rate_limiter.py` → "ALL TESTS PASSED".

## Earth Animal Database (seeded)
Catalogued three species into `animals.json`, one record each with common name, scientific name, family, habitat, behaviour, conservation status, reference:
- Axolotl (Ambystoma mexicanum), Ambystomatidae, lakes of Xochimilco, neotenic aquatic salamander, regenerating limbs, Critically Endangered, IUCN Red List.
- Okapi (Okapia johnstoni), Giraffidae, Congo rainforests, solitary herbivore eating leaves/fruit, Endangered, IUCN Red List.
- Red Panda (Ailurus fulgens), Ailuridae, temperate forests of Himalayas/southwestern China, mostly solitary nocturnal bamboo eater, Endangered, IUCN Red List.

All fields come from the notes in `notes/animals/` (text-only; no network lookup needed — sandbox egress returns 403 from IUCN).
