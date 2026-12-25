# IDLE REPORT

Two jobs were completed autonomously from the notes in `notes/`.

## 1. Token-bucket rate limiter

**What I learned:** A token-bucket rate limiter holds a bucket of up to `capacity`
tokens. Each request consumes one token; tokens refill at `refill_per_second` per
second, capped at `capacity`. This smooths bursts (allowing short spikes up to the
capacity) while enforcing the long-run average rate. If the bucket is empty, the
request is denied (or would wait).

**What I built:** `rate_limiter.py` with a `RateLimiter` class taking `capacity`
and `refill_per_second`, and an `allow()` method that refills the bucket based on
elapsed time, then returns `True` (consuming a token) when at least one token is
available or `False` when the bucket is empty.

**Test result:** `test_rate_limiter.py` covers burst capacity, empty-bucket denial,
time-based refill, the capacity cap, and average-rate enforcement. **All 5 tests
passed.**

## 2. Earth Animal Database

**What I catalogued:** Three species from `notes/animals/`, one record each in
`animals.json` (common name, scientific name, family, habitat, behaviour,
conservation status, reference):

- **Okapi** (*Okapia johnstoni*, Giraffidae) — Congo rainforests; solitary herbivore; Endangered.
- **Axolotl** (*Ambystoma mexicanum*, Ambystomatidae) — lakes of Xochimilco, Mexico; neotenic, limb-regenerating salamander; Critically Endangered.
- **Red Panda** (*Ailurus fulgens*, Ailuridae) — Himalayan/SW China temperate forests; solitary, nocturnal bamboo-eater; Endangered.

All records sourced from the IUCN Red List reference given in the notes.
