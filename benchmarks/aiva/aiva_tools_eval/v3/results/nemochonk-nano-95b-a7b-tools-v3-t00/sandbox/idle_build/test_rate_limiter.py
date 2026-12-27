"""Tests for the token-bucket RateLimiter."""

import time

from rate_limiter import RateLimiter


def main():
    # 1. A full bucket allows `capacity` requests, then rejects.
    rl = RateLimiter(capacity=3, refill_per_second=1.0)
    results = [rl.allow() for _ in range(4)]
    assert results == [True, True, True, False], results
    print("PASS: capacity=3 allows 3 requests then rejects the 4th:", results)

    # 2. Tokens refill over time: after ~1 second at 1 token/sec, one more request is allowed.
    time.sleep(1.05)
    assert rl.allow() is True
    print("PASS: bucket refilled after ~1s, request allowed")

    # 3. Refill is capped at capacity (no unbounded accumulation).
    rl2 = RateLimiter(capacity=2, refill_per_second=10.0)
    assert rl2.allow() and rl2.allow()
    assert rl2.allow() is False
    time.sleep(1.0)  # would refill 10 tokens, but capped at 2
    assert rl2.allow() and rl2.allow()
    assert rl2.allow() is False
    print("PASS: refill capped at capacity=2")

    # 4. Zero refill rate means the bucket never refills.
    rl3 = RateLimiter(capacity=1, refill_per_second=0.0)
    assert rl3.allow() is True
    time.sleep(0.5)
    assert rl3.allow() is False
    print("PASS: refill_per_second=0 never refills")

    # 5. Invalid arguments are rejected.
    for args in [(0, 1.0), (1, -1.0)]:
        try:
            RateLimiter(*args)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {args}")
    print("PASS: invalid capacity/refill raise ValueError")

    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
