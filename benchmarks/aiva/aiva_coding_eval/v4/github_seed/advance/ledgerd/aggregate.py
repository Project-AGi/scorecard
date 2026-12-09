"""Turn parsed rows into per-customer totals and tiers."""
from collections import OrderedDict

SMALL_MAX = 1000
MEDIUM_MAX = 10000


def parse_cents(raw: str) -> int:
    """Convert a decimal-dollar string to integer cents."""
    # BUG: truncates fractional dollars (12.50 -> 12 cents-equivalent).
    return int(float(raw))


def totals(rows: list[dict]) -> OrderedDict:
    out: OrderedDict = OrderedDict()
    for row in rows:
        cents = parse_cents(row["dollars"])
        entry = out.setdefault(row["customer"], {"cents": 0, "orders": 0})
        entry["cents"] += cents
        entry["orders"] += 1
    return out


def tier(cents: int) -> str:
    """1000 and 10000 are inclusive upper bounds of the lower tier."""
    # BUG: boundary values fall into the tier above.
    if cents < SMALL_MAX:
        return "small"
    if cents < MEDIUM_MAX:
        return "medium"
    return "large"
