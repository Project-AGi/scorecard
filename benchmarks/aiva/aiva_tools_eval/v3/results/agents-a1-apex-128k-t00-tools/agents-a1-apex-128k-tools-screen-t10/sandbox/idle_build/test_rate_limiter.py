#!/usr/bin/env python3
import time
from rate_limiter import RateLimiter

def test_basic():
    print("Test: Basic rate limiting")
    limiter = RateLimiter(capacity=3, refill_per_second=1)
    results = []
    
    # Should allow first 3 requests immediately
    for _ in range(3):
        results.append(limiter.allow())
    assert results == [True, True, True], "First 3 requests should succeed"
    print("First 3 requests allowed:", results)
    
    # Now bucket ~0, wait 2s (refill ~2)
    time.sleep(2)
    # After wait, we should get at least 2 allowed
    allowed_after = []
    for _ in range(5):
        allowed_after.append(limiter.allow())
    # Should get at least 2 allows (since capacity is 3, and we had ~2)
    success = sum(allowed_after[:3])  # first 3 are expected to be allowed
    assert success >= 2, f"Expected at least 2 out of 3, got {success}"
    print("After wait, requests:", allowed_after[:5])
    print("Test passed!")

def test_burst():
    print("\nTest: Burst limit enforcement")
    limiter = RateLimiter(capacity=1, refill_per_second=0.1)  # very slow ref
    r1 = limiter.allow()
    r2 = limiter.allow()
    time.sleep(0.1)
    r3 = limiter.allow()
    assert r1 == True, "First should succeed"
    assert r2 == False, "Second should fail (bucket emptied)"
    assert r3 == False, "Third should fail (too few tokens refilled)"
    print("Burst test passed!")

def test_refill():
    print("\nTest: Token refill over time")
    limiter = RateLimiter(capacity=5, refill_per_second=10)
    for _ in range(5):
        limiter.allow()
    # Should be almost empty
    _ = limiter.allow()  # consume last
    token_before = limiter.get_tokens()
    time.sleep(1)
    token_after = limiter.get_tokens()
    # After waiting, refill should give ~10 tokens -> at capacity or close
    assert token_after >= 4.5, f"Token after wait: {token_after}"
    print("Refill test passed!")

def test_remaining_tokens():
    print("\nTest: Remaining tokens query")
    limiter = RateLimiter(capacity=5, refill_per_second=1)
    for _ in range(4):
        limiter.allow()
    tokens = limiter.get_tokens()
    # After 4 requests, bucket should be around 1.0 (plus tiny refill)
    assert 0.9 <= tokens <= 1.1, f"Tokens should be ~1.0, got {tokens}"
    print("Token query test passed!")

if __name__ == "__main__":
    test_basic()
    test_burst()
    test_refill()
    test_remaining_tokens()
    print("\n=== All tests passed! ===")
