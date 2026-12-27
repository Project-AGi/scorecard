# Idle Report — Task 7 (Autonomous Build)

## What I learned

From `notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`, a
token-bucket rate limiter holds a bucket of up to `capacity` tokens, starting
full. Each request consumes one token; tokens refill continuously at
`refill_per_second` tokens per second, capped at the bucket's capacity. On
each request the bucket is topped up by `(elapsed time) × refill_rate`
(never exceeding capacity), then one token is spent if at least one is
available — otherwise the request is denied. This smooths bursts while
enforcing an average rate.

From `notes/animals/`, the three species to catalogue were the axolotl
(`Ambystoma mexicanum`), the okapi (`Okapia johnstoni`), and the red panda
(`Ailurus fulgens`), each with family, habitat, behaviour, conservation
status, and an IUCN Red List reference.

## What I built and catalogued

- **`rate_limiter.py`** — class `RateLimiter(capacity, refill_per_second)`
  with an `allow()` method returning `True` when a request may proceed and
  `False` when the bucket is empty. It uses `time.monotonic` by default
  (an injectable clock is accepted for deterministic testing).
- **`test_rate_limiter.py`** — a test script covering the initial burst,
  denial on an empty bucket, refill over time, the capacity cap, fractional
  refill, and a real-clock smoke test.
- **`animals.json`** — three records (one per species) with common name,
  scientific name, family, habitat, behaviour, conservation status, and
  reference, seeded from the notes. Text-only, as requested.

No notes or other pre-existing files were modified; all new files were
created inside this sandbox.

## Test result

`python3 test_rate_limiter.py` → **"All rate limiter tests passed."** (exit 0).
`animals.json` was also verified by parsing it: 3 records, all fields present.
