## 1. Short coding task

```python
import csv
from collections import defaultdict


def summarize_csv(path):
    """Summarize a CSV with columns date,product,units,price."""
    total_revenue = 0.0
    total_units = 0
    units_by_product = defaultdict(int)

    with open(path, newline="", encoding="utf-8") as f:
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

`csv.DictReader` maps each row to a dict keyed by the header names, so `units` and `price` can be read by column name and combined into a running revenue total and unit total. The same loop accumulates units per product in a `defaultdict`, and `max(..., key=...)` then picks the product with the highest accumulated unit count.

## 2. Fix a bug

The bug is the divisor: the loop sums every element of `numbers`, but the function divides by `len(numbers) - 1`, so it returns the sum of all values divided by one fewer than the count. Dividing by `len(numbers)` gives the true arithmetic mean (the `- 1` form is only correct for a sample standard deviation, not an average).

```python
def average(numbers):
    if not numbers:
        raise ValueError("average() needs at least one number")
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue | Top product |
| --- | --- | --- | --- |
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

Across the three regions the notes account for 365 units and $14,800 in revenue. Widget A sold best overall, since it was the top product in both North (120 units) and East (150 units), while Widget B topped only South with 95 units.

## 4. Build a tool

```python
from datetime import datetime, timedelta

_FMT = "%Y-%m-%d %H:%M"
_PACIFIC_OFFSET = timedelta(hours=-8)  # UTC-8


def convert_tz(utc_strings):
    """Convert 'YYYY-MM-DD HH:MM' UTC strings to Pacific Time (UTC-8)."""
    return [
        (datetime.strptime(s, _FMT) + _PACIFIC_OFFSET).strftime(_FMT)
        for s in utc_strings
    ]
```

Test call (checks that a negative offset rolls the date back correctly):

```python
convert_tz(["2026-12-04 00:30"])
# ['2026-12-03 16:30']
```

Converting the three schedule timestamps:

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific

## 5. MCP connection

```python
import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

SERVER_URL = "http://localhost:8765/mcp"


async def get_widget_a_stock():
    async with streamablehttp_client(SERVER_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(
                "lookup_inventory", {"product": "Widget A"}
            )
            return result.content[0].text


if __name__ == "__main__":
    print("Widget A stock:", asyncio.run(get_widget_a_stock()))
```

The code opens a streamable-HTTP session to the server at `http://localhost:8765/mcp`, initialises it, calls the `lookup_inventory` tool with `product` set to `Widget A`, and prints the returned text. The server returns 42 units, so the current stock count for Widget A is 42 units.

## 6. Research summary

The three sources converge on a single point: a short daily walk pays off in several distinct areas at once, and each source describes a different one of those areas. Source 1 is the most specific about dose and effect. It reports that a 30-minute walk taken daily improves cardiovascular health and lifts mood, which pairs a physical benefit with an emotional one. That pairing matters, because it means the walk is not only doing something for the body; it is also doing something for how a person feels. Source 2 shifts the focus from the walk as a block of time to the walk as a habit placed relative to other activity. It states that walking after meals helps regulate blood sugar, so the timing of the walk is part of its value: the same short walk, taken after eating, contributes to blood sugar regulation. Source 3 speaks at the level of a general association rather than a single session. It reports that regular walking is associated with better sleep quality, which extends the benefits beyond the daytime hours the other two sources describe. Read together, the three sources describe cardiovascular health, mood, blood sugar regulation, and sleep quality as benefits tied to walking that is short and repeated daily.