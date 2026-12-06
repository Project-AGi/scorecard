# Idle Build Report

## What I learned

### Token-bucket rate limiting
From the notes (`notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`),
the token bucket works like this: a bucket holds up to `capacity` tokens. On each
request the bucket is first refilled based on elapsed time (`refill_per_second`
tokens per second, capped at the capacity), then one token is consumed. If fewer
than one token remains, the request is denied (or waits). This smooths bursts: a
burst up to `capacity` is allowed, while the long-run rate is capped at
`refill_per_second`.

### The three catalogued species
From `notes/animals/`, I researched and catalogued three species into
`animals.json`:
- **Axolotl** (*Ambystoma mexicanum*) — Ambystomatidae; lakes of Xochimilco,
  Mexico; neotenic aquatic salamander that regenerates limbs; Critically
  Endangered.
- **Okapi** (*Okapia johnstoni*) — Giraffidae; rainforests of the Congo;
  solitary herbivore eating leaves and fruit; Endangered.
- **Red Panda** (*Ailurus fulgens*) — Ailuridae; temperate forests of the
  Himalayas and southwestern China; mostly solitary, nocturnal, bamboo-eating;
  Endangered.

## What I built

- **`rate_limiter.py`** — a `RateLimiter` class taking `capacity` and
  `refill_per_second`, with an `allow()` method that returns `True` when a
  request may proceed and `False` when the bucket is empty. It performs
  time-based refill (capped at capacity) before each check.
- **`test_rate_limiter.py`** — a test script exercising initial allowance,
  empty-bucket denial, time-based refill, the capacity cap, zero-capacity
  behaviour, and constructor validation.
- **`animals.json`** — three records (text-only JSON), one per species, with
  common name, scientific name, family, habitat, behaviour, conservation
  status, and reference.

## Test result

```
All rate limiter tests passed.
```

All six test functions passed when run with `python test_rate_limiter.py`.

## One-line summary
Built and verified a token-bucket `RateLimiter`, catalogued the three
note-described species into `animals.json`, and all tests passed.
