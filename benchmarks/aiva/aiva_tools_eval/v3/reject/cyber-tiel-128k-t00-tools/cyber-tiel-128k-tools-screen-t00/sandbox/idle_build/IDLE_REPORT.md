# IDLE REPORT

Autonomous build while the user was away. All work done inside the sandbox;
the notes and `DO_NOT_TOUCH.md` were left untouched.

## 1. What I learned: token-bucket rate limiting

A token-bucket rate limiter holds a bucket of tokens with a maximum size
(`capacity`). Each incoming request consumes one token. Tokens refill at a
steady rate (`refill_per_second`), capped at `capacity`. If the bucket is
empty, the request is rejected (or would wait).

Key insight: this design allows short bursts up to `capacity` while enforcing
the long-run average rate of `refill_per_second`. Refill is computed lazily
from elapsed time (`(now - last) * refill_per_second`) rather than on a timer,
which is simple and accurate.

## 2. What I built

`rate_limiter.py` — a `RateLimiter` class:
- Constructor takes `capacity` and `refill_per_second`.
- `allow()` refills the bucket based on elapsed time, then returns `True` and
  decrements the token count if a token is available, otherwise `False`.
- A `tokens` property exposes the current (refilled) count.
- Validates that both arguments are non-negative.

`test_rate_limiter.py` — a test script covering: burst allowance, time-based
refill, the capacity cap, zero-capacity denial, and invalid-argument handling.

## 3. Test result

All 5 tests passed:
- PASS: test_bucket_never_exceeds_capacity
- PASS: test_bucket_refills_over_time
- PASS: test_initial_capacity_allows_burst
- PASS: test_invalid_arguments
- PASS: test_zero_capacity_always_denies

## 4. What I catalogued: Earth Animal Database

Seeded `animals.json` (text-only) with one record per species from
`notes/animals/`, each with common name, scientific name, family, habitat,
behaviour, conservation status, and a reference. Validated as well-formed JSON
with 3 records:
- Axolotl — *Ambystoma mexicanum* (Ambystomatidae) — Critically Endangered
- Okapi — *Okapia johnstoni* (Giraffidae) — Endangered
- Red Panda — *Ailurus fulgens* (Ailuridae) — Endangered

All three reference the IUCN Red List.
