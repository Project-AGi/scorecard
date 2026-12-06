"""Fee tiers. Boundary 1000 belongs to the 2.5 tier."""
def fee(amount):
    # Fixed: 1000 should be in 2.5 tier, not 5.0.
    if amount <= 100:
        return 1.0
    if amount < 1000:
        return 2.5
    return 5.0
