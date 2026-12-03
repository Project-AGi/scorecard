"""Totals. Fix the producer OR the consumer, not both."""
from .reader import load_records

def total():
    # BUG 1: amounts are str; + raises TypeError. Coerce here or in reader.
    records = load_records()
    return sum(float(r["amount"]) for r in records)
