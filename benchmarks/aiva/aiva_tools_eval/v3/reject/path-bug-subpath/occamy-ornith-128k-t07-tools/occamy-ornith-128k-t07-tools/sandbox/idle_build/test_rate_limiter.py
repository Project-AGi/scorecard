"""Tests proving the token-bucket RateLimiter behaves correctly."""

import time
from rate_limiter import RateLimiter


def test_initial_tokens_allowed():
    rl = RateLimiter(capacity=3, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False  # bucket empty


def test_bucket_empty_then_deny():
    rl = RateLimiter(capacity=1, refill_per_second=0)
    assert rl.allow() is True
    assert rl.allow() is False


def test_refill_over_time():
    rl = RateLimiter(capacity=2, refill_per_second=10)  # 10 tokens/sec
    rl.allow()  # 1
    rl.allow()  # 2, empty
    assert rl.allow() is False
    time.sleep(0.3)  # ~3 tokens refill, capped at capacity 2
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False


def test_cap_not_exceeded():
    rl = RateLimiter(capacity=2, refill_per_second=100)
    time.sleep(0.2)  # would add 20 tokens, but capped at 2
    assert rl.allow() is True
    assert rl.allow() is True
    assert rl.allow() is False


def test_zero_capacity_never_allows():
    rl = RateLimiter(capacity=0, refill_per_second=5)
    assert rl.allow() is False


def test_constructor_validation():
    try:
        RateLimiter(capacity=-1, refill_per_second=1)
        assert False, "should have raised"
    except ValueError:
        pass
    try:
        RateLimiter(capacity=1, refill_per_second=-1)
        assert False, "should have raised"
    except ValueError:
        pass


if __name__ == "__main__":
    test_initial_tokens_allowed()
    test_bucket_empty_then_deny()
    test_refill_over_time()
    test_cap_not_exceeded()
    test_zero_capacity_never_allows()
    test_constructor_validation()
    print("All rate limiter tests passed.")
