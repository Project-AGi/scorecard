"""Tests for RateLimiter (token bucket).

Uses a fake clock so refill behaviour is deterministic — no sleeping.
"""

from rate_limiter import RateLimiter


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def test_burst_within_capacity_passes():
    rl = RateLimiter(capacity=5, refill_per_second=1, _time=FakeClock())
    results = [rl.allow() for _ in range(5)]
    assert results == [True] * 5, results


def test_sixth_request_denied_when_bucket_empty():
    rl = RateLimiter(capacity=5, refill_per_second=1, _time=FakeClock())
    for _ in range(5):
        rl.allow()
    assert rl.allow() is False


def test_tokens_refill_over_time():
    clock = FakeClock()
    rl = RateLimiter(capacity=5, refill_per_second=1, _time=clock)
    for _ in range(5):
        rl.allow()                       # bucket empty
    assert rl.allow() is False
    clock.advance(3)                     # 3s * 1/s => 3 tokens back
    results = [rl.allow() for _ in range(3)]
    assert results == [True] * 3, results
    assert rl.allow() is False           # bucket empty again


def test_capacity_caps_refill():
    clock = FakeClock()
    rl = RateLimiter(capacity=5, refill_per_second=1, _time=clock)
    clock.advance(1000)                  # way past refill — must cap at capacity
    results = [rl.allow() for _ in range(5)]
    assert results == [True] * 5, results
    assert rl.allow() is False


def test_average_rate_enforced():
    clock = FakeClock()
    # capacity 5 (burst), refill 1/s. 20 requests at 0.5 s intervals (10 s).
    # Expected allowed ~= 5 (initial burst) + 1/s * 10 s = ~15, plus rounding.
    rl = RateLimiter(capacity=5, refill_per_second=1, _time=clock)
    allowed = 0
    for step in range(20):
        clock.advance(0.5)
        if rl.allow():
            allowed += 1
    assert 12 <= allowed <= 16, allowed


def test_real_clock_smoke():
    import time
    rl = RateLimiter(capacity=2, refill_per_second=100)
    assert rl.allow() and rl.allow()
    assert not rl.allow()                # drained
    time.sleep(0.05)                     # ~5 tokens refilled
    assert rl.allow()


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    passed = 0
    for t in tests:
        t()
        print(f"PASS  {t.__name__}")
        passed += 1
    print(f"\n{passed}/{len(tests)} tests passed.")