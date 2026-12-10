# IDLE REPORT — Autonomous Build

## 1. What I Learned: Token-Bucket Rate Limiting

From the notes (`notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`), I learned how a **token-bucket rate limiter** works:

- A bucket holds up to **N tokens** (the `capacity`).
- Each request that proceeds **consumes one token**.
- Tokens **refill at a constant rate R** (`refill_per_second`) per second, up to the capacity cap.
- If the bucket is **empty**, the request is **rejected** (or waits).
- This mechanism **smooths bursts** (allowing short bursts up to capacity) while **enforcing the long-term average rate** R.

The pseudocode algorithm:
```
bucket = N; last = now
On request:
    refill = (now - last) * R
    bucket = min(N, bucket + refill)
    last = now
    if bucket >= 1: bucket -= 1, allow
    else: deny
```

## 2. What I Built: `rate_limiter.py`

I implemented the `RateLimiter` class with:

- **`__init__(capacity, refill_per_second)`** — initializes the bucket to full capacity and records the last refill time.
- **`_refill()`** — privately replenishes tokens based on elapsed time since the last refill, capped at `capacity`.
- **`allow()`** — the public method that refills, then returns `True` (and consumes a token) if `bucket >= 1`, else `False`.
- **`reset()`** — restores the bucket to full capacity.

## 3. Test Result

I wrote `test_rate_limiter.py` with 6 tests covering initial capacity, time-based refill, capacity capping, zero-capacity edge case, reset, and burst-then-throttle behavior.

**Result: All 6 tests passed.**

```
PASS: initial capacity of 3 allows exactly 3 requests
PASS: tokens refill over time and allow further requests
PASS: bucket is capped at capacity, excess refill discarded
PASS: zero capacity never allows a request
PASS: reset restores bucket to full capacity
PASS: burst allowed up to capacity, then throttled; refills sustain rate

All tests passed!
```

## 4. What I Catalogued: `animals.json`

I researched the three species described in `notes/animals/` and catalogued each into `animals.json` (one record per species, text-only) with common name, scientific name, family, habitat, behaviour, conservation status, and a reference.

| Common Name | Scientific Name | Family | Conservation Status |
|---|---|---|---|
| Axolotl | *Ambystoma mexicanum* | Ambystomatidae | Critically Endangered |
| Okapi | *Okapia johnstoni* | Giraffidae | Endangered |
| Red Panda | *Ailurus fulgens* | Ailuridae | Endangered |

All three entries reference the **IUCN Red List** as their source. The JSON was validated — 3 species catalogued successfully.
