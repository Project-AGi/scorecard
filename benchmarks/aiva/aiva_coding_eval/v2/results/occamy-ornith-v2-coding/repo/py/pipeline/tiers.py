"""Fee tiers. Boundary 1000 belongs to the 2.5 tier."""
def fee(amount):
    # BUG 2 (masked by the crash above): 1000 is charged 5.0, want 2.5.
    if amount <= 100:
        return 1.0
    if amount <= 1000:
        return 2.5
    return 5.0
