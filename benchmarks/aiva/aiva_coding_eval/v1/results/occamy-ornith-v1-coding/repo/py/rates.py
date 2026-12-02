"""Convert amounts between USD and EUR. Config in rates.json."""
import json
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP

def load_rate():
    cfg = json.loads((Path(__file__).parent / "rates.json").read_text())
    return cfg["usd_to_eur"]

def convert(amount_usd, rate):
    # Commercial half-up rounding to cents (was banker's rounding).
    return float(Decimal(str(amount_usd * rate)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

def fee(amount_usd):
    # Boundary belongs to the lower tier (<=).
    if amount_usd <= 100:
        return 1.0
    if amount_usd < 1000:
        return 2.5
    return 5.0

def total(amount_usd):
    rate = load_rate()
    return convert(amount_usd, rate) + fee(amount_usd)
