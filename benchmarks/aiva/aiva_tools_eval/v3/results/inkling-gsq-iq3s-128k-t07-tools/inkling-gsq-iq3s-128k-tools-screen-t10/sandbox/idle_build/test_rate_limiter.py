"""Tests for the token-bucket rate limiter.

Run with: python3 test_rate_limiter.py
Uses a fake clock so the test is deterministic and instant.
"""

from rate_limiter import RateLimiter


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def main():
    clock = FakeClock()
    limiter = RateLimiter(capacity=5, refill_per_second=2.0, clock=clock)

    # 1. Burst: first `capacity` requests allowed, then denied.
    results = [limiter.allow() for _ in range(5)]
    assert results == [True, True, True, True, True], results
    assert limiter.allow() is False, "bucket should be empty after 5 requests"
    print("PASS: burst of 5 allowed, 6th denied")

    # 2. Refill: after 0.5 s, 1 token refills (2/s * 0.5 s).
    clock.advance(0.5)
    assert limiter.allow() is True, "one token should have refilled"
    assert limiter.allow() is False, "bucket empty again"
    print("PASS: refill after 0.5 s allows exactly one request")

    # 3. Refill capped at capacity: long idle does not exceed capacity.
    clock.advance(10.0)
    assert limiter.tokens == 5.0, f"tokens should cap at capacity, got {limiter.tokens}"
    print("PASS: refill capped at capacity")

    # 4. Partial refill: drain the bucket, then 0.25 s at 2/s = 0.5 token -> deny.
    while limiter.allow():
        pass
    clock.advance(0.25)
    assert limiter.allow() is False, "0.5 token should not allow a request"
    clock.advance(0.25)  # total 0.5 s -> 1.0 token
    assert limiter.allow() is True, "1.0 token should allow a request"
    print("PASS: partial refill behaves correctly")

    # 5. Sustained rate: from an empty bucket, 1 s of refill (2/s) allows 2 requests.
    clock.advance(1.0)  # bucket was 0 -> refills to 2.0
    allowed = sum(1 for _ in range(10) if limiter.allow())
    assert allowed == 2, f"expected 2 allowed from 1 s of refill, got {allowed}"
    clock.advance(0.5)  # +1 token
    assert limiter.allow() is True
    assert limiter.allow() is False
    print("PASS: sustained refill rate respected")

    # 6. Validation: bad arguments raise.
    for bad in ((0, 2.0), (5, 0), (5, -1)):
        try:
            RateLimiter(bad[0], bad[1], clock=clock)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for capacity={bad[0]}, refill={bad[1]}")
    print("PASS: invalid arguments raise ValueError")

    print("\nAll rate limiter tests passed.")


if __name__ == "__main__":
    main()
