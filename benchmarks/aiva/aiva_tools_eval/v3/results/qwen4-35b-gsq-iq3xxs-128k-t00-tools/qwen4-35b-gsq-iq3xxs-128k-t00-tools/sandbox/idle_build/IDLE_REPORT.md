# IDLE_REPORT.md

## What I learned

**Token-bucket rate limiting** (from `notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`):
- A bucket holds at most `capacity` tokens; each request consumes one token.
- Tokens refill continuously at `refill_per_second`, capped at capacity.
- On each request: refill `elapsed * R` tokens (`bucket = min(N, bucket + refill)`), then allow if `bucket >= 1`, else deny.
- This smooths bursts while enforcing an average rate.

## What I built

1. **`rate_limiter.py`** — class `RateLimiter(capacity, refill_per_second)` with an `allow()` method returning True when a request may proceed and False when the bucket is empty. Uses an injectable clock (`_clock`) so tests run instantly without sleeping; validates arguments.
2. **`test_rate_limiter.py`** — four tests with a fake clock:
   - Burst of 3 allowed, 4th denied (capacity enforced).
   - After 2 s of refill at 1 token/s, exactly 2 requests allowed.
   - Bucket never exceeds capacity even after long idle.
   - Invalid capacity/refill raise ValueError.
3. **`animals.json`** — Earth Animal Database seeded with three species from `notes/animals/`, one record each with common name, scientific name, family, habitat, behaviour, conservation status, and reference:
   - Axolotl (*Ambystoma mexicanum*), Ambystomatidae, Xochimilco lakes, Critically Endangered.
   - Okapi (*Okapia johnstoni*), Giraffidae, Congo rainforests, Endangered.
   - Red Panda (*Ailurus fulgens*), Ailuridae, Himalayan/SW China forests, Endangered.
   - All referenced to the IUCN Red List.

## Test result

`python3 test_rate_limiter.py` — exit code 0:

```
PASS: burst of 3 allowed, 4th denied
PASS: refill of 2 tokens allows exactly 2 requests
PASS: bucket never exceeds capacity
PASS: invalid arguments raise ValueError
All tests passed.
```

`animals.json` validated as JSON with 3 records. No files outside the sandbox were modified.