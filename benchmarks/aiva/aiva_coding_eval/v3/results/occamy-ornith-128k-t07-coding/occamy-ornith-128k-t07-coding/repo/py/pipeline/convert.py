"""Totals. The amounts reaching here are whatever normalize() made."""
from .reader import load_records
from .normalize import normalize

def total():
    records = normalize(load_records())
    return sum(r["amount"] for r in records)
