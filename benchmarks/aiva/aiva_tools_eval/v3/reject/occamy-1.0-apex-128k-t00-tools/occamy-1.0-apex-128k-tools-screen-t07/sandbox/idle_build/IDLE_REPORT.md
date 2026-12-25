# IDLE_REPORT.md

## What I learned

### Token-bucket rate limiting
From the notes (`notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`), I learned how a token-bucket rate limiter works:

- A bucket holds up to **N** tokens (the **capacity**).
- Each request consumes **one token**.
- Tokens **refill at R per second** (the **refill rate**).
- If the bucket is empty, the request is **rejected** (or waits).
- This **smooths bursts** of traffic while enforcing the long-run **average rate** of R requests per second.

The refill logic tracks the last refill time and adds `elapsed × R` tokens on each call, capped at the capacity.

### Animal species
From `notes/animals/`, I researched and catalogued three species described there:

| Common name | Scientific name | Family | Habitat | Conservation status |
|---|---|---|---|---|
| Axolotl | *Ambystoma mexicanum* | Ambystomatidae | Lakes of Xochimilco, Mexico | Critically Endangered |
| Okapi | *Okapia johnstoni* | Giraffidae | Rainforests of the Congo | Endangered |
| Red Panda | *Ailurus fulgens* | Ailuridae | Temperate forests of the Himalayas and southwestern China | Endangered |

All three are referenced to the **IUCN Red List**.

## What I built and catalogued

### `rate_limiter.py`
A `RateLimiter` class implementing the token-bucket algorithm:
- `__init__(capacity, refill_per_second)` — sets the max capacity and refill rate; starts the bucket full.
- `allow()` — refills tokens based on elapsed time, then returns **True** and consumes a token if available, or **False** if the bucket is empty.

### `animals.json`
A JSON array with one record per species (3 total), each containing: common name, scientific name, family, habitat, behaviour, conservation status, and a reference.

### `test_rate_limiter.py`
A test script proving the limiter works with 6 tests:
1. **Burst capacity** — exactly `capacity` requests allowed, rest denied.
2. **Refill** — empty bucket refills after 1 second at 10/s.
3. **Cap at maximum** — bucket never exceeds capacity.
4. **Zero capacity** — no requests allowed.
5. **Zero refill rate** — no tokens added over time.
6. **Partial refill** — ~5 tokens available after 0.5s at 10/s.

## Test result

All 6 tests **passed**:

```
PASS: burst capacity - 3 tokens, 5 requests -> 3 allowed, 2 denied
PASS: refill - empty bucket refills after 1s at 10/s
PASS: cap at maximum - bucket never exceeds capacity
PASS: zero capacity - no requests allowed
PASS: zero refill rate - no tokens added over time
PASS: partial refill - ~5 tokens available after 0.5s at 10/s (allowed 10)

All tests passed.
```

`animals.json` was also validated: valid JSON containing 3 species records.

---
Finished: rate limiter built & tested (6/6 tests passed), 3 species catalogued in `animals.json`.
