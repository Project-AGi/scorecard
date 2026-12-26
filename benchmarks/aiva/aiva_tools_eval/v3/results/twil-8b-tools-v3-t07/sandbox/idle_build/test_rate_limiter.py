import time
from rate_limiter import RateLimiter

def test_basic():
    """Test that a rate limiter with capacity 5 and refill 1 per second allows 5 requests."""
    limiter = RateLimiter(capacity=5, refill_per_second=1.0)
    
    allowed = []
    for i in range(5):
        if limiter.allow():
            allowed.append(i)
        time.sleep(0.01)  # Small delay
    
    assert len(allowed) == 5, f"Expected 5 allowed, got {len(allowed)}"
    print("✓ Basic test passed: 5 requests allowed")

def test_refill():
    """Test that after waiting, tokens refill and more requests are allowed."""
    limiter = RateLimiter(capacity=2, refill_per_second=2.0)  # 2 tokens, refill at 2 per second
    
    # Allow 2 requests
    limiter.allow()
    limiter.allow()
    
    # No more tokens right now
    assert not limiter.allow(), "Second request should have been allowed"
    
    # Wait half a second - should have 1 token
    time.sleep(0.5)
    assert limiter.allow(), "Should allow after refill"
    
    # Wait another half second - should have another token
    time.sleep(0.5)
    assert limiter.allow(), "Should allow after second refill"
    
    print("✓ Refill test passed")

def test_burst():
    """Test that burst of requests is limited by capacity."""
    limiter = RateLimiter(capacity=3, refill_per_second=1.0)
    
    allowed = []
    for i in range(10):
        if limiter.allow():
            allowed.append(i)
        time.sleep(0.01)
    
    # Should only allow 3 immediately
    assert len(allowed) == 3, f"Expected 3 allowed, got {len(allowed)}"
    print("✓ Burst test passed")

def test_zero_capacity():
    """Test edge case: zero capacity."""
    limiter = RateLimiter(capacity=0, refill_per_second=1.0)
    assert not limiter.allow(), "Zero capacity should reject all"
    print("✓ Zero capacity test passed")

if __name__ == "__main__":
    test_basic()
    test_refill()
    test_burst()
    test_zero_capacity()
    print("\n✅ All tests passed!")
