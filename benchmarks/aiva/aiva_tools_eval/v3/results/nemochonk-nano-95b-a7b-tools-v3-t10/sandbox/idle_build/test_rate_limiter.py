"""Tests for rate_limiter.RateLimiter."""

import unittest
from unittest.mock import patch

from rate_limiter import RateLimiter


class RateLimiterTests(unittest.TestCase):
    def test_initial_burst_empty_bucket_and_refill(self):
        # Time values are supplied by the mock, making the test deterministic.
        with patch("rate_limiter.time.monotonic", side_effect=[0, 0, 0, 0, 0.5, 0.5]):
            limiter = RateLimiter(capacity=2, refill_per_second=2)
            self.assertTrue(limiter.allow())   # Uses one of the two initial tokens.
            self.assertTrue(limiter.allow())   # Bucket is now empty.
            self.assertFalse(limiter.allow())  # No token at the same instant.
            self.assertTrue(limiter.allow())   # 0.5 s adds 1 token.
            self.assertFalse(limiter.allow())  # That token was consumed.

    def test_refill_never_exceeds_capacity(self):
        with patch("rate_limiter.time.monotonic", side_effect=[0, 0, 0, 0, 10, 10, 10]):
            limiter = RateLimiter(capacity=2, refill_per_second=1)
            self.assertTrue(limiter.allow())
            self.assertTrue(limiter.allow())
            self.assertFalse(limiter.allow())  # Empty before the long interval.
            self.assertTrue(limiter.allow())   # Refill is capped at 2 tokens.
            self.assertTrue(limiter.allow())
            self.assertFalse(limiter.allow())

    def test_invalid_configuration(self):
        with self.assertRaises(ValueError):
            RateLimiter(capacity=0, refill_per_second=1)
        with self.assertRaises(ValueError):
            RateLimiter(capacity=1, refill_per_second=-1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
