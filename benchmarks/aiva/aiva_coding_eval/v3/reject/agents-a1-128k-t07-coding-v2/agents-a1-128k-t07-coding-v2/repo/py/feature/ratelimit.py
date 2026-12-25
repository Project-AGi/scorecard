"""Token-bucket rate limiter. IMPLEMENT THIS (see SPEC.md).

Fill in RateLimiter below. The hidden tests verify it against a
reference implementation with randomized parameters, so hardcoding
specific answers cannot pass.
"""


class RateLimiter:
    def __init__(self, capacity, refill_per_second, clock=None):
        raise NotImplementedError

    def allow(self, key):
        raise NotImplementedError
