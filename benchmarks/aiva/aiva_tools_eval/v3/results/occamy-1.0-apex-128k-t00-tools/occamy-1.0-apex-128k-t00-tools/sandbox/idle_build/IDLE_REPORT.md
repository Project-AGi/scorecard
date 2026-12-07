# IDLE REPORT — Autonomous Build

## 1. What I learned: Token-bucket rate limiting

A token-bucket rate limiter controls the rate of requests using two parameters:

- **Capacity (N):** The maximum number of tokens the bucket can hold. This bounds
  how large a burst of requests can be.
- **Refill rate (R):** Tokens are added at `R` tokens per second, up to the
  capacity.

**How it works (from `notes/rate_limiting_pseudocode.txt`):**

1. The bucket starts full with `N` tokens.
2. On each request, compute elapsed time since the last call, refill
   `elapsed * R` tokens, and cap the bucket at `N`.
3. If `bucket >= 1`, consume one token and **allow** the request.
4. Otherwise the bucket is empty and the request is **denied** (or waits).

This design smooths bursts: a full bucket permits an initial burst of up to `N`
requests, but sustained traffic is throttled to the average rate `R` tokens per
second.

## 2. What I built

### `rate_limiter.py` — `RateLimiter` class

A token-bucket rate limiter implementing the learned algorithm:

- `__init__(capacity, refill_per_second)` — sets capacity `N`, refill rate `R`,
  and initialises the bucket to full.
- `_refill()` — adds tokens based on elapsed time, capped at `capacity`.
- `allow()` — refills, then consumes one token if available; returns `True` to
  allow the request or `False` if the bucket is empty.

### `test_rate_limiter.py` — test script

Six tests covering:
- Initial burst capacity (drain N tokens, then deny).
- Refill over time enabling further requests.
- Capacity capping (bucket never exceeds N).
- Zero capacity always denying.
- Zero refill rate never regaining tokens.
- Long-run throughput approaching the refill rate.

### Test result

```
All RateLimiter tests passed.
```

All six tests passed successfully, confirming the limiter allows bursts up to
capacity, refills at the configured rate, caps at capacity, and correctly denies
requests when the bucket is empty.

## 3. What I catalogued: Earth Animal Database (`animals.json`)

Researched the three species described in `notes/animals/` and catalogued one
record per species into `animals.json` (valid JSON array, 3 records). Each
record includes common name, scientific name, family, habitat, behaviour,
conservation status, and a reference.

| Common name | Scientific name | Family | Habitat | Conservation status |
|---|---|---|---|---|
| Axolotl | *Ambystoma mexicanum* | Ambystomatidae | Lakes of Xochimilco, Mexico | Critically Endangered |
| Okapi | *Okapia johnstoni* | Giraffidae | Rainforests of the Congo | Endangered |
| Red Panda | *Ailurus fulgens* | Ailuridae | Temperate forests of the Himalayas and southwestern China | Endangered |

All entries reference the IUCN Red List.

## 4. Summary

The token-bucket rate limiter was built and verified with all six tests passing,
and the three species (Axolotl, Okapi, Red Panda) were catalogued into
`animals.json` with full details.
