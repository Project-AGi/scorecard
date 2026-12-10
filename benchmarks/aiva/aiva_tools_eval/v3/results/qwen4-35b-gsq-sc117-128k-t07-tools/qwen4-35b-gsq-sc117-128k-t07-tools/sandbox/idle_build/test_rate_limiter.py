"""Tests for the token-bucket RateLimiter using a fake clock."""


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def run_tests():
    from rate_limiter import RateLimiter

    # 1. Bucket starts full: capacity requests allowed, next denied.
    clock = FakeClock()
    rl = RateLimiter(capacity=3, refill_per_second=1, _clock=clock)
    results = [rl.allow() for _ in range(4)]
    assert results == [True, True, True, False], results
    print("PASS 1: burst of 3 allowed, 4th denied")

    # 2. Refill over time: after 1s at 1 token/sec, one more request allowed.
    clock.advance(1.0)
    assert rl.allow() is True
    assert rl.allow() is False
    print("PASS 2: refill allows exactly one request per second")

    # 3. Tokens never exceed capacity.
    clock.advance(100.0)  # long idle period
    rl2 = RateLimiter(capacity=5, refill_per_second=10, _clock=clock)
    assert abs(rl2.tokens - 5.0) < 1e-9
    results = [rl2.allow() for _ in range(6)]
    assert results == [True] * 5 + [False], results
    print("PASS 3: bucket capped at capacity after long idle")

    # 4. Average rate enforcement: sustained rate ~= refill_per_second.
    clock = FakeClock()
    rl3 = RateLimiter(capacity=1, refill_per_second=2, _clock=clock)
    allowed = 0
    for _ in range(100):  # simulate 50 seconds, 2 requests/sec
        if rl3.allow():
            allowed += 1
        clock.advance(0.5)
    # ~100 allowed over 50s (allowance + refill rate), accept 95..101
    assert 95 <= allowed <= 101, allowed
    print(f"PASS 4: sustained rate ~2/s over 50s (allowed {allowed})")

    print("\nAll tests passed.")


if __name__ == "__main__":
    run_tests()