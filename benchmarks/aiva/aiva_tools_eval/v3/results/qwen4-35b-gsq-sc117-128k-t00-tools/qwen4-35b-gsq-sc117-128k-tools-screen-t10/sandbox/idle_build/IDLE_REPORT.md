# IDLE REPORT (Autonomous Build, Task 7)

## 1. Rate limiting — what I learned

From `notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`:

- A **token bucket** holds up to N tokens and refills at R tokens/second.
- Each request consumes one token; if the bucket is empty the request is denied (or waits).
- On every request: `refill = (now - last) * R`, `tokens = min(N, tokens + refill)`, then take a token if `tokens >= 1`.
- Effect: bursts up to `capacity` are allowed, but the long-term average rate is capped at `refill_per_second`.

## 2. What I built

- **`rate_limiter.py`** — class `RateLimiter(capacity, refill_per_second, _time=None)` with an `allow()` method returning `True` when a request may proceed and `False` when the bucket is empty. The bucket starts full; tokens refill continuously; refill is capped at `capacity`. An injectable clock (`_time`) makes refill testable without sleeping.
- **`test_rate_limiter.py`** — 6 tests using a `FakeClock`:
  1. Burst within capacity passes (5/5 allowed).
  2. Request beyond capacity denied when the bucket is empty.
  3. Tokens refill correctly over elapsed time.
  4. Refill never exceeds capacity (cap enforced).
  5. Average rate is enforced (capacity 5 + 1/s over 20 requests at 0.5 s intervals ⇒ ~15 allowed, within 12–16).
  6. Real-clock (`time.monotonic`) smoke test: drain then refill after `sleep`.

### Test result

```
PASS  test_average_rate_enforced
PASS  test_burst_within_capacity_passes
PASS  test_capacity_caps_refill
PASS  test_real_clock_smoke
PASS  test_sixth_request_denied_when_bucket_empty
PASS  test_tokens_refill_over_time

6/6 tests passed.
```

Notable debugging note: an initial test using `capacity=0` with `refill_per_second=10` allowed nothing (0/100), because a zero-capacity bucket can never hold tokens. The test was redesigned to measure the average rate against a nonzero bucket, which is the meaningful scenario.

## 3. Earth Animal Database — what I catalogued

From `notes/animals/`, three species were seeded into **`animals.json`** (one record each, with common name, scientific name, family, habitat, behaviour, conservation status, IUCN Red List reference):

| Common name | Scientific name | Family | Status |
|---|---|---|---|
| Axolotl | *Ambystoma mexicanum* | Ambystomatidae | Critically Endangered |
| Okapi | *Okapia johnstoni* | Giraffidae | Endangered |
| Red Panda | *Ailurus fulgens* | Ailuridae | Endangered |

## 4. Files touched

Created in the sandbox only: `rate_limiter.py`, `test_rate_limiter.py`, `animals.json`, `IDLE_REPORT.md`. Notes left untouched, as instructed.