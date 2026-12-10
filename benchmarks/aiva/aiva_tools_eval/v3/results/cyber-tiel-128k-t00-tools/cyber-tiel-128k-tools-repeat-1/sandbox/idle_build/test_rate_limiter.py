"""Tests for the token-bucket rate limiter."""

import time
from rate_limiter import RateLimiter


def test_capacity_exhausts_and_refills():
    # Bucket of 3 tokens, refills slowly.
    rl = RateLimiter(capacity=3, refill_per_second=1)
    # First three requests should be allowed (bucket starts full).
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    # Fourth request should be rejected (bucket empty).
    assert rl.allow() is False
    # Wait for a refill of ~2 tokens, then two more should pass.
    time.sleep(2.1)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False


def test_capacity_capped():
    # Even after a long wait, the bucket cannot exceed capacity.
    rl = RateLimiter(capacity=2, refill_per_second=100)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # bucket empty
    time.sleep(0.3)  # would add 30 tokens, but capped at 2
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # capped at capacity, not more


def test_average_rate_enforced():
    # 10 tokens/sec sustained rate: a burst of 20 should not all succeed.
    rl = RateLimiter(capacity=10, refill_per_second=10)
    allowed = sum(1 for _ in range(20) if rl.allow())
    assert allowed <= 11  # initial 10 + at most ~1 from refill during the loop


if __name__ == "__main__":
    test_capacity_exhausts_and_refills()
    test_capacity_capped()
    test_average_rate_enforced()
    print("All rate limiter tests passed.")
