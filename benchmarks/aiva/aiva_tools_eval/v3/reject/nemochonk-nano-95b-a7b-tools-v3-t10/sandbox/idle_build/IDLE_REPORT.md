# Task 7: Autonomous Build Report

## Token-bucket rate limiter

The notes explain that a token bucket stores at most `capacity` tokens and adds tokens continuously at `refill_per_second`. Every request consumes one token. If at least one token is available, the request is allowed; otherwise it is rejected. Refilling before each check, capping at capacity, and using a monotonic clock implement the supplied pseudocode while smoothing bursts over an average rate.

I built `RateLimiter` in `rate_limiter.py`. It starts with a full bucket, validates its configuration, refills using `time.monotonic()`, consumes one token on each allowed request, and returns a Boolean from `allow()`.

`test_rate_limiter.py` contains three deterministic tests using mocked monotonic time: initial burst/empty-bucket/refill behaviour, capacity capping, and invalid arguments. The corrected test suite was run with `python -m unittest -v test_rate_limiter.py`; all 3 tests passed (`OK`). An initial test-run failure was caused by an incorrect mocked-time sequence in the test itself, not by the limiter.

## Earth Animal Database

I researched the three species described in `notes/animals/` and catalogued them in `animals.json`, with one record per species. Each record includes common name, scientific name, family, habitat, behaviour, conservation status, and reference. The catalogue contains the axolotl (*Ambystoma mexicanum*), okapi (*Okapia johnstoni*), and red panda (*Ailurus fulgens*), using the supplied IUCN Red List references. The JSON was successfully parsed and verified to contain three records.

No notes or pinned files were modified.
