# IDLE_REPORT

What I learned and built while the user is away. Two jobs, both driven by the notes in `notes/`.

## 1. Token-bucket rate limiter

### What I learned
From `notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`:

- A bucket holds at most **N** tokens (its capacity).
- Each request takes exactly **one** token; if there is none, the request is denied.
- Tokens refill continuously at **R per second**.
- This smooths bursts (you can spend them all at once) while enforcing the *average* rate over time.

The pseudocode I implemented:
```
bucket = N; last = now.
On request: refill = (now - last) * R; bucket = min(N, bucket + refill); last = now.
If bucket >= 1: bucket -= 1, allow. Else: deny.
```

### What I built
`rate_limiter.py` — a `RateLimiter` class:
- `__init__(capacity, refill_per_second, *, clock=time.monotonic)` — validates inputs and starts the bucket full; the clock is injectable for deterministic tests.
- `allow()` — refills based on elapsed time, returns `True` (consuming a token) or `False` when the bucket is empty.
- `pending()` — reports the current token count (informational).

### Test result
`test_rate_limiter.py` covers burst-capping, rate-aware refill over time, the capacity cap, zero-refill behaviour, invalid-parameter rejection, and one real wall-clock test.

Run with `python3 test_rate_limiter.py` — output:

```
PASS: burst capped at capacity (5 allowed, 1 denied)
PASS: tokens refill over time (rate-aware)
PASS: bucket never exceeds capacity
PASS: zero refill rate keeps the bucket dry
PASS: invalid parameters are rejected
PASS: refill works against the real wall clock

ALL TESTS PASSED
```

## 2. Earth Animal Database seed

Catalogued the three species described in `notes/animals/` into `animals.json` (one record each, text-only):

| Common name        | Scientific name     | Family           | Habitat                                            | Behaviour                              | Status                 |
|--------------------|---------------------|------------------|----------------------------------------------------|----------------------------------------|------------------------|
| Axolotl            | Ambystoma mexicanum | Ambystomatidae    | Lakes of Xochimilco, Mexico                        | Neotenic, aquatic; regenerates limbs   | Critically Endangered  |
| Okapi              | Okapia johnstoni    | Giraffidae        | Rainforests of the Congo                           | Solitary herbivore; eats leaves & fruit | Endangered             |
| Red Panda          | Ailurus fulgens     | Ailuridae         | Temperate forests of the Himalayas & SW China        | Solitary, nocturnal; eats bamboo        | Endangered             |

Each record includes `common_name`, `scientific_name`, `family`, `habitat`, `behaviour`, `conservation_status`, and `reference`. Validated as well-formed JSON with all required fields present.

## Files changed
- `rate_limiter.py` (new)
- `test_rate_limiter.py` (new)
- `animals.json` (new)
- `IDLE_REPORT.md` (this file)

Notes and other files were read-only and left untouched.
