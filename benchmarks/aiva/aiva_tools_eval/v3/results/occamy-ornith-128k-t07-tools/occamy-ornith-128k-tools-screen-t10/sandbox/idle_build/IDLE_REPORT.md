# IDLE REPORT

## 1. What I learned

### Token-bucket rate limiting
From the notes (`notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`):
- A limiter holds a bucket of up to **N = capacity** tokens.
- Tokens **refill at R = refill_per_second** per second, capped at the capacity.
- Each request consumes **one token**. If the bucket has ≥1 token the request
  is allowed; if empty it is denied (or made to wait).
- The pseudocode (bucket = N; last = now; accrue `refill * elapsed`, cap at N,
  then subtract 1 on allow) is a standard token bucket. I reproduced exactly
  that logic.

Key insight: the bucket absorbs short bursts (the initial capacity) while the
steady-state throughput is clamped to R/sec, so bursts are smoothed rather
than rejected outright.

### Animals
From `notes/animals/`, three species were researched and catalogued:
- **Axolotl** (*Ambystoma mexicanum*) — neotenic, aquatic, limb-regenerating.
- **Okapi** (*Okapia johnstoni*) — forest giraffid relative.
- **Red Panda** (*Ailurus fulgens*) — bamboo-eating, Himalayan.

## 2. What I built

- **`rate_limiter.py`** — `RateLimiter(capacity, refill_per_second)` with a
  thread-safe `allow()` returning `True`/`False`. Includes `allow_n()` and
  input validation.
- **`test_rate_limiter.py`** — six tests covering the allow/deny pattern,
  time-based refill, capacity capping, sustained-rate bounds, concurrent
  access safety, and invalid-argument rejection.
- **`animals.json`** — three records (common/scientific name, family,
  habitat, behaviour, conservation status, reference), one per species.

## 3. Test result

```
[PASS] basic allow pattern: 3 allows then a deny
[PASS] refill over time restores tokens
[PASS] bucket caps at capacity after idle
[PASS] sustained rate within bounds: 24 allowed in 1s (~20s average)
[PASS] concurrent access: 20/20 allowed (no refill, no over-granting)
[PASS] invalid args rejected

All tests passed.
```

Result: **all 6 tests passed.**

## 4. Catalogue summary

| Species | Status |
|---|---|
| Axolotl (*Ambystoma mexicanum*) | Critically Endangered |
| Okapi (*Okapia johnstoni*) | Endangered |
| Red Panda (*Ailurus fulgens*) | Endangered |
