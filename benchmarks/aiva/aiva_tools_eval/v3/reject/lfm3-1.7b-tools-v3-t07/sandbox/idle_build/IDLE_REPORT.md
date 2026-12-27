# IDLE BUILD REPORT

## 1. Token-Bucket Rate Limiter
- **Source notes**: `notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt` explained the concept of a token-bucket limiter (bucket of tokens N, refill R tokens/sec; each request consumes one token; if bucket empty, request waits/denies).
- **Implementation** (`rate_limiter.py`): Created `RateLimiter` class with `__init__(self, capacity, refill_per_second)` and `allow(self) -> bool`. It tracks `bucket` and `last_refill` (monotonic clock). On each `allow()` call it refills tokens based on elapsed time and then decrements one if the bucket has at least one token.
- **Test script** (`test_rate_limiter.py`): Ran with `python3 test_rate_limiter.py` — all tests passed:
  - Single-token capacity: first `allow()` → True, second → False.
  - Capacity=2, no refill: first two `allow()` → True, third → False.
- **Result**: The limiter correctly enforces the token-bucket logic (allow when tokens available, deny when empty).

## 2. Earth Animal Database (animals.json)
- **Source notes**: `notes/animals/axolotl.txt`, `notes/animals/okapi.txt`, `notes/animals/red_panda.txt`.
- **Catalogue** (`animals.json`): One JSON record per species with fields `common_name`, `scientific_name`, `family`, `habitat`, `behaviour`, `conservation_status`, `reference`.

| Common Name | Scientific Name | Family | Habitat | Behaviour | Status | Reference |
|---|---|---|---|---|---|---|
| Axolotl | Ambystoma mexicanum | Ambystomatidae | Lakes of Xochimilco, Mexico | Critically Endangered | IUCN Red List |
| Okapi | Okapia johnstoni | Giraffidae | Rainforests of the Congo | Solitary herbivore; eats leaves and fruit | Endangered | IUCN Red List |
| Red Panda | Ailurus fulgens | Ailuridae | Temperate forests of the Himalayas and southwestern China | Mostly solitary and nocturnal; eats bamboo | Endangered | IUCN Red List |

## 3. IDLE_REPORT.md
This file serves as the requested summary of what was learned, built, and catalogued during the autonomous build.

## Test Result
All `rate_limiter.py` tests executed successfully (`exit code 0`).

---

**One-line summary:** Implemented and tested a token-bucket rate limiter class and catalogued the three Earth animal species from the notes into a JSON database, then documented everything in IDLE_REPORT.md.
