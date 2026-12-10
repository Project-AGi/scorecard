# Idle Report

## 1. Token-bucket rate limiter

Learned: a token bucket holds up to N tokens; each request consumes one; tokens refill at R/sec; when empty, the request is rejected. Refill is computed lazily from elapsed time (`bucket = min(N, bucket + elapsed*R)`), so no background thread is needed.

Built: `rate_limiter.py` with `RateLimiter(capacity, refill_per_second)` and `allow()` returning True/False. Uses `time.monotonic()` and lazy refill, caps tokens at capacity, and validates constructor args.

Test: `test_rate_limiter.py` — burst of capacity 3 at 2 tokens/sec, empty-bucket rejection, refill after sleep, capacity cap, fresh-limiter full start. Result: "All rate limiter tests passed."

## 2. Earth Animal Database

Catalogued three species into `animals.json` (one record each: common name, scientific name, family, habitat, behaviour, conservation status, reference):

- Axolotl (Ambystoma mexicanum), Ambystomatidae, lakes of Xochimilco, Mexico, neotenic aquatic salamander that regenerates limbs, Critically Endangered, IUCN Red List.
- Okapi (Okapia johnstoni), Giraffidae, rainforests of the Congo, solitary herbivore eating leaves and fruit, Endangered, IUCN Red List.
- Red Panda (Ailurus fulgens), Ailuridae, temperate forests of the Himalayas and southwestern China, mostly solitary and nocturnal, eats bamboo, Endangered, IUCN Red List.

Research: cross-checked against Wikipedia summaries (axolotl neotenic/aquatic; okapi endemic to NE DRC, monotypic Giraffidae; red panda eastern Himalayas/SW China). Notes' data matched the sources; no discrepancies found.
