"""Render a per-customer summary table."""
from .aggregate import tier, totals


def summary(customers: list[str], rows: list[dict]) -> str:
    by_name = totals(rows)
    out = ["customer,cents,tier"]
    for name in sorted(customers):
        entry = by_name.get(name)
        # BUG: customers with no orders disappear from the report.
        if not entry:
            continue
        out.append(f"{name},{entry['cents']},{tier(entry['cents'])}")
    return "\n".join(out)
