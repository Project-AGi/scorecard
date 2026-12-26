# IDLE_REPORT.md

## What I Learned

A token-bucket rate limiter works by maintaining a bucket of tokens. Each request consumes one token. Tokens refill at a constant rate (tokens per second). If the bucket is empty, the request cannot proceed (or waits). This algorithm smooths burst traffic while enforcing an average rate limit.

## What I Built

Created `rate_limiter.py` with a `RateLimiter` class:

- `__init__(capacity, refill_per_second)`: initializes the bucket with full capacity and sets the refill rate.
- `allow()`: returns `True` if a token is available (consumes one token), `False` if no tokens are available. It automatically refills tokens based on elapsed time.

The implementation uses a floating-point token count and a timestamp for last refill.

## Test Results

Created `test_rate_limiter.py` with four test cases:

1. **Basic test**: With capacity 5 and refill 1 per second, exactly 5 requests are allowed.
2. **Refill test**: With capacity 2 and refill 2 per second, after 2 requests, waiting 0.5 seconds refills 1 token and allows another request; waiting another 0.5 seconds refills another token and allows a third.
3. **Burst test**: With capacity 3 and refill 1 per second, only 3 requests are allowed immediately; subsequent requests are blocked until refill.
4. **Zero capacity test**: With capacity 0, all requests are rejected.

All tests passed successfully.

## What Was Catalogued

Created `animals.json` with three species records (one per species) from `notes/animals/`:

1. **Axolotl** (*Ambystoma mexicanum*) - Critically Endangered, family Ambystomatidae, habitat Xochimilco lakes.
2. **Okapi** (*Okapia johnstoni*) - Endangered, family Giraffidae, habitat Congo rainforests.
3. **Red Panda** (*Ailurus fulgens*) - Endangered, family Ailuridae, habitat Himalayan and Chinese forests.

All records include common name, scientific name, family, habitat, behaviour, conservation status, and reference (IUCN Red List).
