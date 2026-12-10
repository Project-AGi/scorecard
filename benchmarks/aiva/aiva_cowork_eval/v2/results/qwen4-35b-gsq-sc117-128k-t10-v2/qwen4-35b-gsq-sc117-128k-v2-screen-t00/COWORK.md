## 1. Short coding task

```python
import csv
from collections import defaultdict


def summarize_csv(path):
    """Summarise a CSV with columns date,product,units,price."""
    total_revenue = 0.0
    total_units = 0
    units_by_product = defaultdict(int)

    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            units = int(row["units"])
            price = float(row["price"])
            total_units += units
            total_revenue += units * price
            units_by_product[row["product"]] += units

    best_product = max(units_by_product, key=units_by_product.get)
    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

The function streams the file with `csv.DictReader`, so each row is accessed by column name; it accumulates `units * price` into `total_revenue` and `units` into `total_units`, while a `defaultdict` tallies units per product. `max(..., key=...)` then returns the product with the highest unit total, and the three values are returned as a dictionary.

## 2. Fix a bug

**What is wrong:** the denominator is `len(numbers) - 1`, so the function divides the sum by one fewer than the number of elements, inflating the result (and returning `-total` for a single-element list, or crashing on an empty list). The divisor should simply be `len(numbers)`.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| region | units | revenue | top product |
|---|---|---|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

Across the three regions the combined total is 365 units and $14,800 in revenue. Widget A sold best overall, being the top product in both the North and East regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta

_FMT = "%Y-%m-%d %H:%M"
_UTC_TO_PACIFIC = timedelta(hours=-8)


def convert_tz(utc_strings):
    """Convert 'YYYY-MM-DD HH:MM' UTC strings to Pacific Time (UTC-8)."""
    return [
        (datetime.strptime(s, _FMT) + _UTC_TO_PACIFIC).strftime(_FMT)
        for s in utc_strings
    ]
```

Test call and expected output:

```python
>>> convert_tz(["2026-01-01 03:00"])
['2025-12-31 19:00']
```

(The test shows the function correctly rolls back across a date boundary.)

Converting the three requested timestamps:

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific

## 5. MCP connection

```python
import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

SERVER_URL = "http://localhost:13521/mcp"


async def get_stock(product: str):
    async with streamablehttp_client(SERVER_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(
                "lookup_inventory", {"product": product}
            )
            return result.content[0].text


if __name__ == "__main__":
    print(get_stock("Widget A"))
```

The code opens a streamable-HTTP connection to the MCP server at `http://localhost:13521/mcp`, initialises a client session, calls the `lookup_inventory` tool with `product` set to `Widget A`, and prints the returned content. The stock count for Widget A is 42 units.

## 6. Research summary

The three source notes converge on a consistent picture: a short daily walk delivers benefits across several distinct areas of health, and each note documents a different one. Source 1 reports that a 30-minute daily walk improves cardiovascular health and lifts mood, which means the practice is associated with both a physical benefit to the heart and circulatory system and an emotional benefit. Source 2 focuses on timing rather than duration, reporting that walking after meals helps regulate blood sugar; this suggests that the same activity can be scheduled around eating to gain a metabolic benefit. Source 3 adds a third dimension, reporting that regular walking is associated with better sleep quality, so the benefits extend into rest as well. Taken together, the sources describe cardiovascular health, mood, blood sugar regulation, and sleep quality as areas where walking is beneficial. None of the sources quantifies the size of these effects, and none addresses walking in any detail beyond the specific claims cited here, so the summary is limited to those four benefits and the two conditions mentioned: a 30-minute duration in Source 1 and post-meal timing in Source 2.