# IDLE REPORT

## What I learned

**Token-bucket rate limiting.** A token-bucket rate limiter holds a bucket of
tokens up to a maximum `capacity`. Each request consumes one token; tokens
refill continuously at `refill_per_second` per second. If the bucket is empty,
the request is rejected (or would wait). This smooths bursts while enforcing an
average rate over time. The refill logic is:

```
refill = (now - last) * refill_per_second
bucket = min(capacity, bucket + refill)
last = now
```

If `bucket >= 1`, consume a token and allow; otherwise deny. The bucket is
capped at `capacity`, so a long idle period never lets it grow beyond the max.

## What I built

`rate_limiter.py` — a `RateLimiter` class taking `capacity` and
`refill_per_second`, with an `allow()` method that refills the bucket based on
elapsed time, then returns `True` (a token was available and consumed) or
`False` (bucket empty).

`test_rate_limiter.py` — three tests:
- **Capacity exhaustion + refill:** 3 tokens allowed, 4th rejected, then a
  2-second wait allows 2 more and rejects the next.
- **Capacity cap:** after a long wait the bucket never exceeds `capacity`.
- **Average-rate enforcement:** a burst of 20 requests against a 10-token
  bucket does not all succeed.

## Test result

All three tests passed (`python3 test_rate_limiter.py` -> "All rate limiter
tests passed."). The limiter correctly rejects requests when empty, refills
over time, and caps the bucket at capacity.

## What I catalogued

Seeded `animals.json` with three species from `notes/animals/`, one record
each (common name, scientific name, family, habitat, behaviour, conservation
status, reference):

1. **Axolotl** (*Ambystoma mexicanum*, Ambystomatidae) — lakes of Xochimilco,
   Mexico; neotenic aquatic salamander that regenerates limbs; Critically
   Endangered.
2. **Okapi** (*Okapia johnstoni*, Giraffidae) — rainforests of the Congo;
   solitary herbivore eating leaves and fruit; Endangered.
3. **Red Panda** (*Ailurus fulgens*, Ailuridae) — temperate forests of the
   Himalayas and SW China; solitary, nocturnal, bamboo-eating; Endangered.

All records reference the IUCN Red List.
