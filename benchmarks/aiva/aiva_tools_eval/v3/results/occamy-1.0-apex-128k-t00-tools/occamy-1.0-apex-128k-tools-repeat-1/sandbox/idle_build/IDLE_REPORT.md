# IDLE REPORT — Autonomous Build

## 1. What I Learned: Token-Bucket Rate Limiting

From the notes in `notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`, I learned how a **token-bucket rate limiter** works:

- A bucket holds up to **N** tokens (the `capacity`).
- Each request consumes **one token**.
- Tokens **refill at R per second** (`refill_per_second`), proportional to elapsed time.
- The bucket is **capped at N** — tokens never accumulate beyond capacity.
- If the bucket is empty when a request arrives, the request is **rejected** (or waits).

This design **smoothes bursts**: a full bucket allows a short burst of N requests, but enforces the long-term average rate R. It is a classic, widely used pattern (e.g., API rate limiting, network traffic shaping).

The pseudocode I followed:
```
bucket = N; last = now
On request:
    refill = (now - last) * R
    bucket = min(N, bucket + refill)
    last = now
    if bucket >= 1: bucket -= 1, allow
    else: deny
```

## 2. What I Built

### `rate_limiter.py` — `RateLimiter` class
- **`__init__(capacity, refill_per_second)`** — initialises the bucket to full (`capacity`) and records the last-refill time.
- **`_refill()`** — private helper that adds `elapsed * refill_per_second` tokens, capped at `capacity`, based on time since the last call.
- **`allow()`** — public method that refills, then checks `bucket >= 1.0`. If enough tokens, it deducts one and returns `True`; otherwise returns `False`.

### `test_rate_limiter.py` — test script
Five tests covering:
1. **Initial burst** — a fresh bucket of capacity 3 allows exactly 3 requests, then denies.
2. **Refill over time** — after draining, waiting ~0.3s refills enough tokens (capped at capacity).
3. **Capacity cap** — a long idle never lets the bucket exceed `capacity`.
4. **Zero capacity** — always denies.
5. **Burst then average** — burst of 5 allowed, then sustained rate limited by refill (2 tokens/sec).

### Test Result
```
All RateLimiter tests passed.
```
All 5 tests passed (exit code 0), confirming the limiter correctly allows up to capacity, denies when empty, refills proportionally over time, and caps at capacity.

## 3. What I Catalogued: Earth Animal Database (`animals.json`)

Researched the three species described in `notes/animals/` and catalogued one record per species into `animals.json` (valid JSON, 3 records). Each record includes common name, scientific name, family, habitat, behaviour, conservation status, and a reference.

| Common Name | Scientific Name | Family | Habitat | Conservation Status |
|---|---|---|---|---|
| **Axolotl** | *Ambystoma mexicanum* | Ambystomatidae | Lakes of Xochimilco, Mexico | Critically Endangered |
| **Okapi** | *Okapia johnstoni* | Giraffidae | Rainforests of the Congo | Endangered |
| **Red Panda** | *Ailurus fulgens* | Ailuridae | Temperate forests of the Himalayas and southwestern China | Endangered |

- **Axolotl** — neotenic salamander that stays aquatic and regenerates limbs.
- **Okapi** — solitary herbivore; eats leaves and fruit.
- **Red Panda** — mostly solitary and nocturnal; eats bamboo.

All three reference the **IUCN Red List** as their conservation reference.

## 4. Summary

Built a working token-bucket `RateLimiter` (all 5 tests passed) and catalogued three threatened species (Axolotl, Okapi, Red Panda) into `animals.json`.
