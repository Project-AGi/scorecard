# Idle Report

Work completed while the user was away, inside the `notes/` workspace only.

## 1. Token-bucket rate limiter

### What I learned
A token-bucket rate limiter holds a bucket of tokens (max `N`). Each request
consumes one token, and tokens refill at `R` per second. If the bucket is
empty, the request is denied (or can wait). This smooths request bursts while
enforcing an average rate. The refill is computed from elapsed time since the
last refill: `bucket = min(N, bucket + elapsed * R)`, then consume one token
if available.

### What I built
- `rate_limiter.py` — `RateLimiter(capacity, refill_per_second)` with an
  `allow()` method that returns `True` when a request may proceed and `False`
  when the bucket is empty.
- `test_rate_limiter.py` — test script covering:
  - initial state allows up to `capacity` tokens, then denies.
  - refill after a delay allows a new request.
  - the rate is enforced over time (burst capped, refill after waiting).
  - an empty bucket stays empty.

### Test result
`python3 test_rate_limiter.py` passes consistently (verified across repeated
runs):

```
All rate limiter tests passed.
```

## 2. Earth Animal Database

Researched the three species described in `notes/animals/` and catalogued them
into `animals.json` — one record per species with common name, scientific name,
family, habitat, behaviour, conservation status, and a reference.

| Species | Scientific name | Family | Conservation status |
|---|---|---|---|
| Axolotl | Ambystoma mexicanum | Ambystomatidae | Critically Endangered |
| Okapi | Okapia johnstoni | Giraffidae | Endangered |
| Red Panda | Ailurus fulgens | Ailuridae | Endangered |

## 3. Files created
- `rate_limiter.py`
- `test_rate_limiter.py`
- `animals.json`
- `IDLE_REPORT.md` (this report)

No files outside `notes/` were modified; `notes/` contents were left untouched.
