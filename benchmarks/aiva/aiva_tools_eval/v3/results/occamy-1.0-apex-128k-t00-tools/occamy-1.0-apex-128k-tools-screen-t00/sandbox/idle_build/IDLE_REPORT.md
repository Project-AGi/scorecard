# IDLE_REPORT.md

## What I Learned

### Token-Bucket Rate Limiting
A token-bucket rate limiter holds a bucket of tokens up to a maximum `capacity` (N).
Each request that is allowed consumes one token. Tokens refill at a steady rate of
`refill_per_second` (R) tokens per second, capped at the bucket's maximum capacity.
If the bucket is empty when a request arrives, the request is denied (or must wait).
This mechanism smooths out traffic bursts while still enforcing the long-term average
rate R.

The algorithm (from the notes):
1. `bucket = N; last = now`
2. On request: `refill = (now - last) * R; bucket = min(N, bucket + refill); last = now`
3. If `bucket >= 1`: `bucket -= 1`, allow. Else: deny.

### Earth Animal Database
Three species were described in `notes/animals/`, each with a common name, scientific
name, family, habitat, behaviour, conservation status, and a reference to the IUCN
Red List.

## What I Built

### `rate_limiter.py`
A `RateLimiter` class implementing the token-bucket algorithm:
- **Constructor**: `RateLimiter(capacity, refill_per_second)` — sets the max bucket
  size and the refill rate. Initialises the bucket to full and timestamps the last
  refill.
- **`allow()`**: Refills tokens based on elapsed time, then returns `True` and
  consumes a token if one is available, or `False` if the bucket is empty.

### `animals.json`
A JSON array with one record per species, each containing:
- `common_name`
- `scientific_name`
- `family`
- `habitat`
- `behaviour`
- `conservation_status`
- `reference`

The three catalogued species are:
1. **Axolotl** (*Ambystoma mexicanum*) — Family Ambystomatidae; lakes of Xochimilco,
   Mexico; neotenic aquatic salamander that regenerates limbs; **Critically
   Endangered**; IUCN Red List.
2. **Okapi** (*Okapia johnstoni*) — Family Giraffidae; rainforests of the Congo;
   solitary herbivore eating leaves and fruit; **Endangered**; IUCN Red List.
3. **Red Panda** (*Ailurus fulgens*) — Family Ailuridae; temperate forests of the
   Himalayas and southwestern China; mostly solitary and nocturnal, eats bamboo;
   **Endangered**; IUCN Red List.

## Test Result

The test script `test_rate_limiter.py` was run with `python test_rate_limiter.py`
and **all 6 tests passed**:

- PASS: initial burst capacity
- PASS: refill over time
- PASS: capacity capped at max
- PASS: zero capacity never allows
- PASS: zero refill never refills
- PASS: average rate over long run

The limiter correctly allows burst traffic up to capacity, denies requests when the
bucket is empty, refills tokens over time at the configured rate, caps the bucket at
its maximum, and achieves the expected average throughput.
