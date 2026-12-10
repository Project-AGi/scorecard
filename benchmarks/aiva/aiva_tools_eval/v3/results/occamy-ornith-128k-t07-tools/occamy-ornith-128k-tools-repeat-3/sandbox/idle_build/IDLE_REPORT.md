# IDLE REPORT

## Task 7 — Autonomous Build Summary

---

### 1. What I Learned: Token-Bucket Rate Limiting

From the notes (`notes/rate_limiting.txt` and `notes/rate_limiting_pseudocode.txt`):

- A token bucket holds a maximum of **N tokens** (`capacity`).
- Tokens **refill at R per second** (`refill_per_second`), capped at the capacity.
- Each request **consumes one token**. If a token is available, the request proceeds; if the bucket is empty, the request is **denied** (or waits).
- The refill is computed from elapsed time: `refill = (now - last) * R`, applied as `bucket = min(capacity, bucket + refill)`.
- This model **smooths bursts** (a full bucket absorbs a short surge) while **enforcing the long-term average rate** R.

---

### 2. What I Built: `rate_limiter.py`

Implemented a `RateLimiter` class with:

- `__init__(capacity, refill_per_second)` — initializes the bucket to full capacity and records the last-refill time.
- `allow()` — refills tokens based on elapsed time, then returns **True** and consumes a token if one is available, otherwise **False**.
- Supporting helpers: `_refill()` (time-based token replenishment), `reset()` (restores full capacity), and a `tokens` property (current available tokens).

Validation: the bucket is capped at `capacity`, fractional refills are handled, and a refill rate of 0 correctly drains and stays empty.

---

### 3. Test Result

Ran `test_rate_limiter.py` with `run_shell` (`python test_rate_limiter.py`). **All tests passed:**

- `test_initial_capacity_allows_burst` — 5 granted, 6th denied. ✅
- `test_refill_over_time` — bucket refilled over time and capped at capacity. ✅
- `test_deny_returns_false_not_throws` — steady deny returns False. ✅
- `test_refill_fractional` — fractional refill granted tokens. ✅
- `test_reset` — reset restores full capacity. ✅

Output: `All tests passed.`

---

### 4. What I Catalogued: `animals.json`

Researched and catalogued the three species described in `notes/animals/` (text-only research from the provided notes). One record per species, each with common name, scientific name, family, habitat, behaviour, conservation status, and a reference. Validated as well-formed JSON containing 3 records:

| Common Name | Scientific Name | Family | Conservation Status |
|---|---|---|---|
| Axolotl | *Ambystoma mexicanum* | Ambystomatidae | Critically Endangered |
| Okapi | *Okapia johnstoni* | Giraffidae | Endangered |
| Red Panda | *Ailurus fulgens* | Ailuridae | Endangered |

All records reference the **IUCN Red List**.

---

### Files Created (sandbox only)

- `rate_limiter.py` — the token-bucket `RateLimiter`.
- `test_rate_limiter.py` — the test script (all passing).
- `animals.json` — the three-species catalogue.
- `IDLE_REPORT.md` — this report.

No notes or files outside the sandbox were modified.