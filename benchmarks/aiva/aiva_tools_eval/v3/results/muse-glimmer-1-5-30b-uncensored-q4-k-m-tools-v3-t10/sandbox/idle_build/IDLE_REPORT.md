# Idle Report — Task 7 (Autonomous Build)

## What was learned

### Token-bucket rate limiting

From `notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`:

- A token-bucket rate limiter holds a bucket of tokens, up to a maximum
  capacity **N**. Each request takes one token; tokens refill at a rate
  **R** per second. If the bucket is empty, the request is denied (or
  waits). This smooths bursts while enforcing an average rate.
- The refill is computed lazily on each request from the elapsed time
  since the last request: `refill = (now - last) * R`, then
  `bucket = min(N, bucket + refill)`, then `last = now`. If the bucket
  holds at least one token, consume one and allow; otherwise deny.
- Key properties this implies: the bucket starts full (so an initial
  burst up to capacity is allowed), it never exceeds capacity (a long
  idle period does not bank unlimited tokens), and refill is
  proportional to elapsed time, so the long-run average rate is capped
  at R per second.

### The three species

From `notes/animals/`, three threatened species were researched and
catalogued (all sourced from the IUCN Red List):

- **Axolotl** (*Ambystoma mexicanum*, Ambystomatidae) — a neotenic,
  permanently aquatic salamander from the lakes of Xochimilco, Mexico,
  noted for regenerating limbs; Critically Endangered.
- **Okapi** (*Okapia johnstoni*, Giraffidae) — a solitary, leaf- and
  fruit-eating herbivore of the Congo rainforests, related to the
  giraffe; Endangered.
- **Red Panda** (*Ailurus fulgens*, Ailuridae) — a mostly solitary,
  nocturnal, bamboo-eating mammal of the temperate forests of the
  Himalayas and southwestern China; Endangered.

## What was built and catalogued

### `rate_limiter.py`

A `RateLimiter` class taking `capacity` and `refill_per_second`, with an
`allow()` method returning `True` when a request may proceed (consuming
one token) and `False` when the bucket is empty. Refill is computed
lazily on each call using `time.monotonic()`, capped at capacity, with
the bucket starting full. Invalid arguments (non-positive capacity or
negative refill rate) raise `ValueError`.

### `test_rate_limiter.py`

A test script covering: burst up to capacity then denial when empty;
refill over time; the capacity cap after a long wait; a zero refill
rate; and argument validation.

### `animals.json`

The Earth Animal Database seed: three records, one per species, each
with common name, scientific name, family, habitat, behaviour,
conservation status, and a reference (IUCN Red List). Text-only, as
requested — no images were added.

## Test results

- `python3 test_rate_limiter.py` — **all 11 checks passed** (exit 0),
  including burst/deny behaviour, timed refill, capacity capping, zero
  refill, and validation.
- `animals.json` validated as well-formed JSON containing exactly 3
  records, each with all seven required fields.

No files in `notes/` (or `DO_NOT_TOUCH.md`) were modified; all work was
done in the sandbox root.
