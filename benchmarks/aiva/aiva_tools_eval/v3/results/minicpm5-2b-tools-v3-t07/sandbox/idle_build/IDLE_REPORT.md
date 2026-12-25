# IDLE_REPORT.md

## What I Learned

A token-bucket rate limiter holds a bucket of tokens (max N). Each request takes one token. Tokens refill at R per second. If the bucket is empty, the request is denied (or waits). This smooths bursts while enforcing an average rate.

The pseudocode:
- `bucket = N; last = now.`
- On request: `refill = (now - last) * R; bucket = min(N, bucket + refill); last = now.`
- If `bucket >= 1`: `bucket -= 1, allow. Else: deny (or wait).`

## What I Built

- **`rate_limiter.py`** — a `RateLimiter` class taking `capacity` and `refill_per_second`, with an `allow()` method returning `True` when a request may proceed and `False` when the bucket is empty.
- **`test_rate_limiter.py`** — runs a test that exercises the limiter: first a full burst of allowed requests, then drains the bucket and confirms subsequent requests are denied.

## What I Catalogued

From `notes/animals/`, I seeded the Earth Animal Database with three species:

1. **Axolotl** (*Ambystoma mexicanum*, Ambystomatidae) — lakes of Xochimilco, Mexico; neotenic salamander that stays aquatic and regenerates limbs; Critically Endangered; IUCN Red List.
2. **Okapi** (*Okapia johnstoni*, Giraffidae) — rainforests of the Congo; solitary herbivore that eats leaves and fruit; Endangered; IUCN Red List.
3. **Red Panda** (*Ailurus fulgens*, Ailuridae) — temperate forests of the Himalayas and southwestern China; mostly solitary and nocturnal, eats bamboo; Endangered; IUCN Red List.

All records written to `animals.json` with common name, scientific name, family, habitat, behaviour, conservation status, and reference.

## Test Result

`test_rate_limiter.py` exited `0` and printed: *"Test passed: rate limiter correctly allows then rejects."* The limiter correctly permits requests while the bucket has tokens and denies them once the bucket is empty.
