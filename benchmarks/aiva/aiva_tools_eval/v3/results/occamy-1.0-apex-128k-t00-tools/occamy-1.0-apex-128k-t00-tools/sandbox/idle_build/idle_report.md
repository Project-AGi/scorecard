# Idle Build Report

## 1. What I Learned: Token-Bucket Rate Limiting

From the notes (`notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`), I learned how a token-bucket rate limiter works:

- A bucket holds up to **N** tokens (`capacity`).
- Tokens **refill at R per second** (`refill_per_second`).
- Each request **consumes one token**.
- If the bucket is **empty**, the request is **denied** (or waits).
- This mechanism **smooths bursts** while enforcing an **average rate** over time.

The pseudocode confirms the algorithm: on each request, compute elapsed time, add `elapsed * R` tokens (capped at `N`), then deduct one token if available.

## 2. What I Built: `rate_limiter.py`

I implemented the `RateLimiter` class with:

- **`__init__(capacity, refill_per_second)`** — initialises the bucket to full capacity and records the last refill time.
- **`_refill()`** — adds tokens based on elapsed time, capped at `capacity`.
- **`allow()`** — returns `True` if a token is available (and consumes one), otherwise `False`.

### Test Script: `test_rate_limiter.py`

I wrote five tests covering:
1. Initial tokens are allowed, then denied when empty.
2. Tokens refill over time.
3. Bucket is capped at `capacity`.
4. Zero capacity always denies.
5. Burst followed by throttling.

### Test Result

```
All RateLimiter tests passed.
```

All 5 tests passed successfully, proving the limiter works as intended.

## 3. What I Catalogued: `animals.json`

I researched the three species described in `notes/animals/` and catalogued them into `animals.json` (one record per species, text-only). Each record includes common name, scientific name, family, habitat, behaviour, conservation status, and a reference.

| Common Name | Scientific Name | Family | Conservation Status |
|---|---|---|---|
| Axolotl | *Ambystoma mexicanum* | Ambystomatidae | Critically Endangered |
| Okapi | *Okapia johnstoni* | Giraffidae | Endangered |
| Red Panda | *Ailurus fulgens* | Ailuridae | Endangered |

All three entries were validated as valid JSON (3 records).

## Summary

The token-bucket rate limiter is built and fully tested, and the Earth Animal Database has been seeded with three catalogued species.
