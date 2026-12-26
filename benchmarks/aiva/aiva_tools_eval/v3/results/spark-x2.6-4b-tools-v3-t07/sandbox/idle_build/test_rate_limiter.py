"""Tests for the token-bucket RateLimiter in rate_limiter.py."""

import time

from rate_limiter import RateLimiter


def test_initial_state_allows_up_to_capacity():
    limiter = RateLimiter(capacity=3, refill_per_second=10.0)
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is True
    # Bucket is now empty -> next request denied
    assert limiter.allow() is False


def test_refill_enables_requests_after_delay():
    limiter = RateLimiter(capacity=1, refill_per_second=10.0)
    assert limiter.allow() is True  # consumes the single token
    assert limiter.allow() is False

    # Wait 0.1 s -> 1 token refilled (10 tokens/s * 0.1 s = 1 token)
    time.sleep(0.1)
    assert limiter.allow() is True


def test_rate_is_enforced_over_time():
    limiter = RateLimiter(capacity=2, refill_per_second=1.0)
    # Consume the whole bucket, then the next request is denied
    assert limiter.allow() is True
    assert limiter.allow() is True
    assert limiter.allow() is False
    # Wait for refill (1 token/s * 1.1 s)
    time.sleep(1.1)
    # Only 1 token refilled, so exactly one more request may proceed
    assert limiter.allow() is True
    assert limiter.allow() is False
    assert limiter.allow() is False


def test_empty_bucket_stays_empty():
    limiter = RateLimiter(capacity=1, refill_per_second=1.0)
    assert limiter.allow() is True
    assert limiter.allow() is False
    # No time passes, so the bucket stays empty
    assert limiter.allow() is False


if __name__ == "__main__":
    test_initial_state_allows_up_to_capacity()
    test_refill_enables_requests_after_delay()
    test_rate_is_enforced_over_time()
    test_empty_bucket_stays_empty()
    print("All rate limiter tests passed.")
