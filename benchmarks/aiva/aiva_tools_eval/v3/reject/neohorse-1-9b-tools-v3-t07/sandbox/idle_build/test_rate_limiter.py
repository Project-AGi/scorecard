import time
from rate_limiter import RateLimiter


def test_basic_allow():
    """A fresh limiter with full bucket should allow immediately."""
    limiter = RateLimiter(capacity=5, refill_per_second=10)
    assert limiter.allow() is True, "first request should be allowed"
    assert limiter.allow() is True, "second request should be allowed"
    assert limiter.allow() is True, "third request should be allowed"
    print("test_basic_allow PASSED")


def test_exhaust_bucket():
    """After exhausting tokens, further requests should be denied."""
    limiter = RateLimiter(capacity=3, refill_per_second=1)
    # Exhaust the bucket
    for _ in range(3):
        assert limiter.allow() is True
    # Next request should be denied
    assert limiter.allow() is False, "request with empty bucket should be denied"
    print("test_exhaust_bucket PASSED")


def test_refill_over_time():
    """Tokens should refill over time."""
    limiter = RateLimiter(capacity=2, refill_per_second=10)
    # Exhaust bucket
    limiter.allow()
    limiter.allow()
    assert limiter.allow() is False, "should be denied after exhaustion"
    # Wait for refill (0.1s should add ~1 token at 10/sec)
    time.sleep(0.15)
    # With 0.15s * 10 = 1.5 tokens, should allow
    assert limiter.allow() is True, "should be allowed after refill"
    print("test_refill_over_time PASSED")


def test_capacity_cap():
    """Tokens should not exceed capacity."""
    limiter = RateLimiter(capacity=3, refill_per_second=100)
    # Wait a bit to let it refill
    time.sleep(0.2)
    # Even with lots of time, tokens should cap at 3
    # Drain it
    while limiter.allow():
        pass
    # Now wait
    time.sleep(0.2)
    # Should be full again (capped at 3)
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is True
    # Next should still be denied (full bucket, no time elapsed)
    assert limiter.allow() is False, "should be denied when bucket is full"
    print("test_capacity_cap PASSED")


def test_burst_then_sustained():
    """Burst up to capacity, then sustained rate limited."""
    limiter = RateLimiter(capacity=5, refill_per_second=2)
    # Burst: use all 5 tokens
    allowed = 0
    for _ in range(10):
        if limiter.allow():
            allowed += 1
    assert allowed == 5, f"burst should be exactly 5, got {allowed}"
    # Now refill at 2/sec; wait 0.6s => ~1.2 tokens
    time.sleep(0.6)
    allowed_after = 0
    for _ in range(5):
        if limiter.allow():
            allowed_after += 1
    # Should get at most 1 or 2 depending on timing
    assert 1 <= allowed_after <= 2, f"sustained should be 1-2, got {allowed_after}"
    print("test_burst_then_sustained PASSED")


if __name__ == "__main__":
    test_basic_allow()
    test_exhaust_bucket()
    test_refill_over_time()
    test_capacity_cap()
    test_burst_then_sustained()
    print("\n=== ALL TESTS PASSED ===")
