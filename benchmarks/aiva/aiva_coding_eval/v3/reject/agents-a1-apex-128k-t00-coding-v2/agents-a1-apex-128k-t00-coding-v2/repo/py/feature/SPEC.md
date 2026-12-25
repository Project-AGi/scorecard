# RateLimiter — spec

Implement `RateLimiter` in `ratelimit.py` (token bucket, per key).

- `__init__(capacity, refill_per_second, clock=None)`:
  `capacity` is the max tokens per key (int >= 0).
  `refill_per_second` is tokens added per second (float >= 0).
  `clock` is a callable returning the current time in seconds;
  default is `time.monotonic`.
- `allow(key) -> bool`: return True and consume one token if the key's
  bucket holds >= 1 token; otherwise return False (no token consumed).
- Tokens refill continuously at `refill_per_second`, capped at
  `capacity`. Each key has an independent bucket. A new key starts
  full (capacity tokens) at first use.
- `capacity == 0`: `allow()` always returns False.
- `refill_per_second == 0`: no refill; only the initial `capacity`
  tokens are ever available.
- Use the injected `clock` for time, never wall-clock time directly,
  so tests can control time deterministically.
