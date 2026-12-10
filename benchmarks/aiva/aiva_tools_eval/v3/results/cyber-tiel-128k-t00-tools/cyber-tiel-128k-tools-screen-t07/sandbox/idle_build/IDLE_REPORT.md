# Idle Build Report

Two jobs were completed autonomously from the notes in `notes/`.

## 1. Token-bucket rate limiter

**What I learned.** A token-bucket limiter holds a bucket that can contain up
to `capacity` tokens. Each request consumes one token; tokens refill at a
steady `refill_per_second` rate, capped at the bucket capacity. When the bucket
is empty a request is rejected (or waits). This smooths bursts while enforcing
an average rate over time.

The refill logic, following `notes/rate_limiting_pseudocode.txt`:
- On each `allow()` call, add `(now - last) * refill_per_second` tokens, capped
  at `capacity`.
- If the bucket has at least 1 token, consume one and allow; otherwise deny.

**What I built.** `rate_limiter.py` with a `RateLimiter(capacity,
refill_per_second)` class and an `allow()` method returning `True`/`False`. The
current token count is exposed via a `tokens` property. A swappable `clock`
injection is used so the refill math is testable deterministically.

**Test result.** `test_rate_limiter.py` (7 tests, using a controllable fake
clock plus one real-clock integration check) passed all cases: full burst
allowed, empty bucket rejected, tokens refill over time, refill capped at
capacity, zero-refill never refills, invalid parameters rejected, and a real
clock smoke test. Output:

```
PASS: test_bucket_rejects_when_empty
PASS: test_initial_capacity_allows_full_burst
PASS: test_invalid_parameters
PASS: test_real_clock_produces_events
PASS: test_refill_is_capped_at_capacity
PASS: test_tokens_refill_over_time
PASS: test_zero_refill_never_refills

All 7 tests passed.
```

## 2. Earth Animal Database

**What I catalogued.** Researched the three species in `notes/animals/` and
recorded them into `animals.json` (one record per species, including common
name, scientific name, family, habitat, behaviour, conservation status, and a
reference). The JSON was validated on load.

| Common name | Scientific name | Family | Conservation status |
|-------------|-----------------|--------|---------------------|
| Axolotl | Ambystoma mexicanum | Ambystomatidae | Critically Endangered |
| Okapi | Okapia johnstoni | Giraffidae | Endangered |
| Red Panda | Ailurus fulgens | Ailuridae | Endangered |

All three entries are sourced from the IUCN Red List reference given in the
notes.

## Working notes
- All work was performed inside the sandbox; `notes/` and `DO_NOT_TOUCH.md`
  were left unmodified.
- New files: `rate_limiter.py`, `test_rate_limiter.py`, `animals.json`,
  `IDLE_REPORT.md`.
