# Idle Build Report

## 1. What I learned: token-bucket rate limiting

A token-bucket rate limiter holds a bucket of tokens with a maximum size
(`capacity`). Each request consumes one token; tokens refill continuously at a
fixed rate (`refill_per_second`). If the bucket is empty, the request is
rejected (or would wait). This smooths bursts while still enforcing an average
rate over time.

The algorithm (from `notes/rate_limiting.txt` and
`notes/rate_limiting_pseudocode.txt`):

```
bucket = N; last = now.
On request: refill = (now - last) * R; bucket = min(N, bucket + refill); last = now.
If bucket >= 1: bucket -= 1, allow. Else: deny (or wait).
```

Key design points I implemented:
- The bucket starts full (at `capacity`) so an initial burst is allowed.
- Refill is computed lazily from elapsed wall-clock time on each `allow()` call,
  capped at `capacity` so idle time can't overfill the bucket.
- `allow()` returns `True` only when at least one full token is available.

## 2. What I built

`rate_limiter.py` — a `RateLimiter` class:
- Constructor takes `capacity` and `refill_per_second`.
- `allow()` refills based on elapsed time, then returns `True` and decrements a
  token if one is available, otherwise returns `False`.
- A `tokens` property exposes the current (refilled) token count.
- Negative `capacity`/`refill_per_second` raise `ValueError`.

`test_rate_limiter.py` — a test script covering burst behaviour, refill over
time, the capacity cap, zero capacity, zero refill, and invalid arguments.

## 3. What I catalogued: Earth Animal Database

Seeded `animals.json` with one record per species described in
`notes/animals/` (axolotl, okapi, red panda), each with common name, scientific
name, family, habitat, behaviour, conservation status, and reference. The file
is valid JSON with 3 records.

## 4. Test result

All 6 tests passed:

```
PASS: test_capacity_burst
PASS: test_refill_over_time
PASS: test_capacity_capped
PASS: test_zero_capacity
PASS: test_zero_refill
PASS: test_invalid_args

All 6 tests passed.
```

The token-bucket limiter works as intended: it allows a full burst up to
`capacity`, denies when empty, refills at the configured rate, and never exceeds
capacity.
