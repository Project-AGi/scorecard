# IDLE REPORT

## What I learned

### Token-bucket rate limiting
A token bucket holds up to `capacity` (N) tokens and refills at `refill_per_second` (R) tokens per second. Each request that proceeds consumes exactly one token; if the bucket is empty the request is denied. This smooths short bursts (drawn from the stored tokens) while still enforcing the long-term average rate R, since the bucket can only refill at R tokens/sec. The refill is proportional to elapsed time and is capped at the bucket capacity so idle time never overflows it.

### Earth Animal Database — three species
I researched the three species described in `notes/animals/` and cross-checked each one (IUCN Red List pages were Cloudflare-blocked, so I confirmed the details against Wikipedia's cited sources, which agree with the notes):

| Common name | Scientific name | Family | Habitat | Conservation status |
|---|---|---|---|---|
| Axolotl | *Ambystoma mexicanum* | Ambystomatidae | Lakes of Xochimilco, Mexico | Critically Endangered |
| Okapi | *Okapia johnstoni* | Giraffidae | Rainforests of the Congo | Endangered |
| Red Panda | *Ailurus fulgens* | Ailuridae | Temperate forests of the Himalayas and SW China | Endangered |

## What I built

- **`rate_limiter.py`** — a `RateLimiter` class taking `capacity` and `refill_per_second`, with an `allow()` method that refills the bucket based on elapsed time, consumes one token when available, and returns `True`/`False`.
- **`test_rate_limiter.py`** — a test script covering burst capacity, empty-bucket denial, per-second refill, the capacity cap, rate enforcement from empty, strict bool return, zero-capacity behavior, and a burst-drain-refill cycle.
- **`animals.json`** — one record per species (common name, scientific name, family, habitat, behaviour, conservation status, and a reference).

## Test result

All tests passed (exit code 0):

```
PASS: full bucket of 3 serves 3 requests (got 3)
PASS: empty bucket is denied
PASS: bucket refills ~1 token per second
PASS: first token available after idle
PASS: second token available after idle
PASS: third request denied: capped at capacity=2
PASS: rate-limited pass count ~10/s (got 10)
PASS: rate enforced: 10 tokens from empty took 1.00s (~10/s)
PASS: allow() returns strict bool
PASS: zero-capacity bucket is always denied
PASS: burst: 1st allowed
PASS: burst: 2nd allowed
PASS: burst: 3rd denied
PASS: after refill: allowed again

All tests passed.
```

## What I catalogued
Three species — the axolotl, okapi, and red panda — catalogued into `animals.json` with all required fields and verified references.
