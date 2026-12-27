# IDLE REPORT

## Learned
- **Token-bucket rate limiter**: A token-bucket rate limiter holds a bucket of tokens (max N). Each request takes one token. Tokens refill at R per second. If the bucket is empty, the request waits (or is rejected). This smooths bursts while enforcing an average rate.
- **Pseudocode**:
  ```
  bucket = N; last = now.
  On request: refill = (now - last) * R; bucket = min(N, bucket + refill); last = now.
  If bucket >= 1: bucket -= 1, allow. Else: deny (or wait).
  ```

## Built
- Implemented a Python `RateLimiter` class in `rate_limiter.py` with `capacity`, `refill_per_second`, and `allow()` method returning True/False.
- Added helper methods `get_bucket()` and `reset()`.
- Created a test script `test_rate_limiter.py` that demonstrates the limiter with two scenarios:
  1. Small bucket (5 tokens) with high refill (10 refills/sec) – allows many rapid requests, then enforces the limit.
  2. Large bucket (100 tokens) with low refill (2 refills/sec) – allows fewer requests over time.
- Test output shows the limiter correctly allows/denies requests according to the bucket state.

## Catalogued
- **axolotl**
  - Common Name: Axolotl
  - Scientific Name: Ambystoma mexicanum
  - Family: Ambystomatidae
  - Habitat: lakes of Xochimilco, Mexico
  - Behaviour: neotenic salamander that stays aquatic and regenerates limbs
  - Conservation Status: Critically Endangered
  - Reference: IUCN Red List
- **okapi**
  - Common Name: Okapi
  - Scientific Name: Okapia johnstoni
  - Family: Giraffidae
  - Habitat: rainforests of the Congo
  - Behaviour: solitary herbivore; eats leaves and fruit
  - Conservation Status: Endangered
  - Reference: IUCN Red List
- **red_panda**
  - Common Name: Red Panda
  - Scientific Name: Ailurus fulgens
  - Family: Ailuridae
  - Habitat: temperate forests of the Himalayas and southwestern China
  - Behaviour: mostly solitary and nocturnal; eats bamboo
  - Conservation Status: Endangered
  - Reference: IUCN Red List

## Test Result
- The test script ran successfully; the limiter behaves as expected:
  - With a small bucket, rapid requests are allowed, then limited after the bucket empties.
  - With a large bucket, requests are spread out as tokens refill slowly.
- The JSON file `animals.json` contains the three species with the required fields.