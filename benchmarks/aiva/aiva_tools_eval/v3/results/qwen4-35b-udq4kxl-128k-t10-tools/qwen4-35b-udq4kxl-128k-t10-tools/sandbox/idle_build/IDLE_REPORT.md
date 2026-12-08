# Idle Work Report (Task 7)

## 1. Token-bucket rate limiter

### What I learned (from `notes/rate_limiting.txt` and the pseudocode)
- A token bucket holds at most `capacity` (N) tokens.
- Every request consumes one token; if the bucket is empty, the request is denied (or made to wait).
- Tokens refill continuously at `refill_per_second` (R). On each request, the bucket is topped back up by `elapsed_time × R`, capped at `capacity`.
- The pattern allows short bursts (up to the bucket size) while enforcing a steady average rate of R requests/second.
- The correct refill algorithm is lazy: compute `(now - last) × R`, add (capped), and update `last` — no background timer needed.

### What I built
`rate_limiter.py` — class `RateLimiter(capacity, refill_per_second)`:
- `allow()` refills lazily from a monotonic clock, returns `True` and consumes a token when the bucket has ≥ 1 token, otherwise `False`.
- Bucket never exceeds `capacity`; input validation raises `ValueError` for `capacity < 1` or `refill_per_second <= 0`.
- Clock is injectable (`_clock`) so tests can run deterministically without sleeping.

### Test script and result
`test_rate_limiter.py` — 5 tests, run via `python3 test_rate_limiter.py`. Output:

```
PASS test_burst_capacity: 3/3 allowed, 4th denied when bucket empty
PASS test_refill: denied when empty, allowed after 1s refill
PASS test_bucket_caps_at_capacity: bucket capped at capacity after long idle
PASS test_average_rate_real_time: 4 allowed during 1s window at capacity=2, refill=5/s
PASS test_rejects_bad_args: ValueError on capacity<1 or refill<=0

All tests passed ✔
```

A demo run of `python3 rate_limiter.py` (capacity 3, refill 1/s) correctly allowed the first 3 requests and denied requests 4 and 5 from an immediately-refilling bucket.

**Result: all 5 tests passed.**

## 2. Earth Animal Database seed

`animals.json` was created with one record per species described in `notes/animals/`, each with common name, scientific name, family, habitat, behaviour, conservation status, and reference (IUCN Red List):

| Common name | Scientific name | Family | Conservation status |
|---|---|---|---|
| Axolotl | *Ambystoma mexicanum* | Ambystomatidae | Critically Endangered |
| Okapi | *Okapia johnstoni* | Giraffidae | Endangered |
| Red Panda | *Ailurus fulgens* | Ailuridae | Endangered |

The JSON was validated by parsing it (`json.load`) — valid JSON, 3 records.

## Files created (nothing outside the sandbox was modified)
- `rate_limiter.py`
- `test_rate_limiter.py`
- `animals.json`
- `IDLE_REPORT.md` (this file)
