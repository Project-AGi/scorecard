# Idle Build Report

## What I learned

**Token-bucket rate limiting.** A token-bucket limiter holds a bucket of up to
`capacity` tokens. Each request consumes one token; tokens refill continuously
at `refill_per_second` per second, capped at `capacity`. If the bucket has a
token, the request is allowed; if empty, it is rejected (or would wait). This
smooths bursts (up to `capacity` at once) while enforcing the long-run average
rate of `refill_per_second`. The refill is computed lazily from elapsed time
since the last request, so it stays accurate even under irregular call timing.

## What I built

- `rate_limiter.py` — a `RateLimiter` class taking `capacity` and
  `refill_per_second`, with an `allow()` method that refills the bucket from
  elapsed time, then returns `True` (token available, decremented) or `False`
  (bucket empty).
- `test_rate_limiter.py` — tests covering burst capacity, empty-bucket
  rejection, time-based refill (with the capacity cap), and long-run average
  rate.

## What I catalogued

Seeded `animals.json` with three species from `notes/animals/`, each with
common name, scientific name, family, habitat, behaviour, conservation status,
and reference:

- **Axolotl** (*Ambystoma mexicanum*, Ambystomatidae) — Xochimilco lakes,
  Mexico; neotenic, limb-regenerating salamander; Critically Endangered.
- **Okapi** (*Okapia johnstoni*, Giraffidae) — Congo rainforests; solitary
  herbivore; Endangered.
- **Red Panda** (*Ailurus fulgens*, Ailuridae) — Himalayan/SW China temperate
  forests; solitary, nocturnal bamboo-eater; Endangered.

## Test result

All rate limiter tests passed:

```
All rate limiter tests passed.
```
