# IDLE REPORT

## 1. What I learned: token-bucket rate limiting

A token bucket holds at most `capacity` tokens. Each request consumes one
token; tokens refill continuously at `refill_per_second`, capped at capacity.
If the bucket is empty, the request is denied (or waits). This smooths bursts
while enforcing the long-run average rate.

The reference pseudocode:
```
bucket = N; last = now.
On request: refill = (now - last) * R; bucket = min(N, bucket + refill); last = now.
If bucket >= 1: bucket -= 1, allow. Else: deny.
```

## 2. What I built

`rate_limiter.py` — a `RateLimiter` class taking `capacity` and
`refill_per_second`, with an `allow()` method that refills the bucket based on
elapsed time, then returns `True` (consuming a token) when at least one token
is available and `False` when the bucket is empty.

`test_rate_limiter.py` — four tests covering burst capacity, time-based
refill, the capacity cap, and a zero refill rate.

## 3. What I catalogued

`animals.json` — three species from `notes/animals/`, one record each with
common name, scientific name, family, habitat, behaviour, conservation status,
and reference:
- Axolotl (*Ambystoma mexicanum*, Ambystomatidae) — Critically Endangered
- Okapi (*Okapia johnstoni*, Giraffidae) — Endangered
- Red Panda (*Ailurus fulgens*, Ailuridae) — Endangered

## 4. Test result

All tests passed:
```
PASS: capacity burst -> 3 allowed, rest denied
PASS: bucket refills over time
PASS: refill capped at capacity
PASS: zero refill rate stays empty
ALL TESTS PASSED
```
