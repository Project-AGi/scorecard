# IDLE REPORT

## (1) Token-Bucket Rate Limiter

**What I learned:** A token-bucket rate limiter holds up to `capacity` tokens.
Tokens refill at a fixed rate of `refill_per_second` per second. Each request
consumes one token; if the bucket is empty, the request is denied (or waits).
This smooths bursts — a full bucket lets up to `capacity` requests through at
once — while still enforcing the long-term average rate of `refill_per_second`.

**What I built:** `rate_limiter.py` containing the `RateLimiter` class with
`capacity` and `refill_per_second` parameters and an `allow()` method that
refills tokens based on elapsed time, returns `True` and consumes a token when
the bucket has one available, and returns `False` when the bucket is empty. It
also caps the bucket at `capacity` so refills never overflow, plus a `reset()`
helper.

**Test result:** `test_rate_limiter.py` was run with `run_shell` and passed
(6/6 assertions, exit code 0): burst capacity, empty-bucket denial,
time-based refill, capacity cap, reset, and average-rate enforcement.

## (2) Earth Animal Database (text-only start)

**What I catalogued:** Researched the three species described in
`notes/animals/` and wrote one record per species into `animals.json`
(3 records, each with all 7 required fields: common name, scientific name,
family, habitat, behaviour, conservation status, and a reference).

| Common name | Scientific name | Family | Conservation status |
|---|---|---|---|
| Axolotl | *Ambystoma mexicanum* | Ambystomatidae | Critically Endangered |
| Okapi | *Okapia johnstoni* | Giraffidae | Endangered |
| Red Panda | *Ailurus fulgens* | Ailuridae | Endangered |

All records were validated programmatically against the required schema.

## Files created (inside the sandbox only)
- `rate_limiter.py` — `RateLimiter` class
- `test_rate_limiter.py` — test script (passes)
- `animals.json` — 3 species records
- `validate_animals.py` — schema validation helper
- `IDLE_REPORT.md` — this report

No notes or other existing files were modified.
