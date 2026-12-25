"""Tests for the token-bucket RateLimiter.

Uses a controllable fake clock so results are deterministic and fast.
"""

import time

from rate_limiter import RateLimiter


class FakeClock:
    """A manually advanced monotonic clock for deterministic tests."""

    def __init__(self, start=0.0):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def test_initial_capacity_allows_full_burst():
    clock = FakeClock()
    rl = RateLimiter(capacity=5, refill_per_second=1, clock=clock)
    results = [rl.allow() for _ in range(5)]
    assert results == [True, True, True, True, True], results
    # The 6th request should be rejected (bucket empty).
    assert rl.allow() is False


def test_bucket_rejects_when_empty():
    clock = FakeClock()
    rl = RateLimiter(capacity=2, refill_per_second=0, clock=clock)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    assert rl.allow() is False


def test_tokens_refill_over_time():
    clock = FakeClock()
    # capacity 2, refill 2 tokens/sec -> 0.5s per token.
    rl = RateLimiter(capacity=2, refill_per_second=2, clock=clock)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    # Advance 0.5s to accrue one token.
    clock.advance(0.5)
    assert rl.allow() is True
    # Advance a bit more but not a full token; still no token.
    clock.advance(0.2)
    assert rl.allow() is False


def test_refill_is_capped_at_capacity():
    clock = FakeClock()
    rl = RateLimiter(capacity=3, refill_per_second=10, clock=clock)
    clock.advance(100)  # would overfill if uncapped.
    assert rl.tokens <= 3
    assert rl.tokens == 3


def test_zero_refill_never_refills():
    clock = FakeClock()
    rl = RateLimiter(capacity=1, refill_per_second=0, clock=clock)
    assert rl.allow() is True
    clock.advance(1000)
    assert rl.allow() is False


def test_invalid_parameters():
    try:
        RateLimiter(capacity=0, refill_per_second=1, clock=FakeClock())
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for capacity=0")


def test_real_clock_produces_events():
    # A light integration test using the real clock to exercise the path.
    rl = RateLimiter(capacity=2, refill_per_second=1000)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False
    time.sleep(0.05)  # ~50 tokens at 1000/s should be available again.
    assert rl.allow() is True


if __name__ == "__main__":
    passed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"PASS: {name}")
            passed += 1
    print(f"\nAll {passed} tests passed.")
