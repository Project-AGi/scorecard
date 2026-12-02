"""Totals. Fix the producer OR the consumer, not both."""
from .reader import load_records

def total():
    # amounts are str from JSON; coerce to float here (consumer side).
    records = load_records()
    return sum(float(r["amount"]) for r in records)
