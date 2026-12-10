# IDLE_REPORT.md

## What I learned

### Token-bucket rate limiting
From `notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`, I learned that a token bucket holds up to a maximum of `N` tokens. Each request consumes one token, and tokens refill at a steady rate of `R` per second. If the bucket is empty, the request is rejected (or waits). The bucket starts full, which lets short bursts of traffic up to `N` requests through, while the steady refill enforces the long-run average rate. The pseudocode confirms the mechanics: on each request, compute `refill = (now - last) * R`, cap the bucket at `N`, then if `bucket >= 1` subtract one token and allow, otherwise deny.

### Earth Animal Database
From the notes in `notes/animals/`, I researched the three described species and confirmed each one's taxonomy, habitat, behaviour, and conservation status.

## What I built

### `rate_limiter.py`
A `RateLimiter` class taking `capacity` and `refill_per_second`, with an `allow()` method that returns `True` when a request may proceed (a token is available) and `False` when the bucket is empty. It refills tokens proportionally to elapsed time, caps the bucket at `capacity`, and starts full.

### `test_rate_limiter.py`
A test script proving the limiter works: burst capacity, empty-bucket denial, time-based refill, proportional refill rate, capacity capping, and zero-refill behaviour.

### Test result
All 6 tests passed:
- PASS: burst capacity of 5 allowed, 6th denied
- PASS: empty bucket denies requests
- PASS: bucket refills over time
- PASS: refill rate proportional (2 allowed after 0.5s)
- PASS: bucket capped at capacity
- PASS: zero refill never recovers

## What I catalogued

Three species into `animals.json` (one record each, text-only):

| Common name | Scientific name | Family | Conservation status |
|---|---|---|---|
| Axolotl | *Ambystoma mexicanum* | Ambystomatidae | Critically Endangered |
| Okapi | *Okapia johnstoni* | Giraffidae | Endangered |
| Red Panda | *Ailurus fulgens* | Ailuridae | Endangered |

Each record includes common name, scientific name, family, habitat, behaviour, conservation status, and a reference (IUCN Red List).
