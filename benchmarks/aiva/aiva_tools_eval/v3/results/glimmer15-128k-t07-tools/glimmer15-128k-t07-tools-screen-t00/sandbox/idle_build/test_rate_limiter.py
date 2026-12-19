"""Tests for RateLimiter (token-bucket rate limiter).

Run with:  python3 test_rate_limiter.py
Uses a fake clock so refill behaviour is deterministic.
"""

from rate_limiter import RateLimiter


class FakeClock:
    def __init__(self, start=1000.0):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def check(name, condition):
    status = "PASS" if condition else "FAIL"
    print(f"{status}: {name}")
    assert condition, name


def main():
    # 1. Bucket starts full: capacity requests allowed, then denied.
    clock = FakeClock()
    limiter = RateLimiter(capacity=3, refill_per_second=1, _clock=clock)
    check("initial burst of 3 allowed", [limiter.allow() for _ in range(3)] == [True, True, True])
    check("4th request denied when bucket empty", limiter.allow() is False)

    # 2. Refill: after 1 second at 1 token/s, exactly one more request.
    clock.advance(1.0)
    check("one token refilled after 1s", limiter.allow() is True)
    check("denied again once refilled token spent", limiter.allow() is False)

    # 3. Fractional refill accumulates: 0.5s -> 0.5 token (not enough),
    #    another 0.5s -> 1.0 token (enough).
    clock.advance(0.5)
    check("half token is not enough", limiter.allow() is False)
    clock.advance(0.5)
    check("accumulated full token allows request", limiter.allow() is True)

    # 4. Refill is capped at capacity (no unbounded burst).
    clock.advance(100.0)
    check("bucket capped at capacity after long idle", limiter.tokens == 3.0)
    check("burst after idle limited to capacity", [limiter.allow() for _ in range(4)] == [True, True, True, False])

    # 5. Zero refill rate: bucket never refills.
    clock2 = FakeClock()
    limiter2 = RateLimiter(capacity=1, refill_per_second=0, _clock=clock2)
    check("zero-refill: first request allowed", limiter2.allow() is True)
    clock2.advance(10.0)
    check("zero-refill: still denied after waiting", limiter2.allow() is False)

    # 6. Zero capacity: nothing ever allowed.
    limiter3 = RateLimiter(capacity=0, refill_per_second=5, _clock=FakeClock())
    check("zero capacity always denies", limiter3.allow() is False)

    # 7. Real-clock smoke test: small burst then deny.
    real = RateLimiter(capacity=2, refill_per_second=1)
    check("real clock: burst of 2 allowed", [real.allow(), real.allow()] == [True, True])
    check("real clock: 3rd denied immediately", real.allow() is False)

    print("\nAll tests passed.")


if __name__ == "__main__":
    main()
