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

    best_product = (
        max(units_by_product, key=units_by_product.get)
        if units_by_product
        else None
    )

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

`csv.DictReader` keys each row by the header names, so `units` and `price` can be read by column name and converted to numbers; each row's `units * price` is added to `total_revenue` and its `units` to both `total_units` and a per-product tally. `best_product` is then the key of that tally with the largest value, found with `max(..., key=...)`.

## 2. Fix a bug

**What is wrong:** the loop sums the numbers correctly, but the return statement divides by `len(numbers) - 1` instead of `len(numbers)`, so the result is the sum divided by one fewer than the number of items — too high for any non-empty list, and a `ZeroDivisionError` for a single-element list.

**Corrected script:**

```python
def average(numbers):
    if not numbers:
        return 0.0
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

Across the three regional notes there are 365 units and $14,800 in revenue in total. Widget A sold best overall, since it is the top product in two of the three regions — North (120 units) and East (150 units) — while Widget B leads only in the South (95 units).

## 4. Build a tool

```python
from datetime import datetime, timedelta

PACIFIC_OFFSET = timedelta(hours=-8)   # Pacific = UTC-8 (fixed offset)
FMT = "%Y-%m-%d %H:%M"


def convert_tz(utc_strings):
    """Convert 'YYYY-MM-DD HH:MM' UTC strings to Pacific (UTC-8) strings."""
    return [(datetime.strptime(s, FMT) + PACIFIC_OFFSET).strftime(FMT)
            for s in utc_strings]
```

**Test call and expected output:**

```python
>>> convert_tz(["2026-01-01 00:30"])
['2025-12-31 16:30']
```

**Converting the three schedule timestamps:**

```python
>>> convert_tz(["2026-12-04 15:00", "2026-12-04 18:30", "2026-12-04 22:00"])
['2026-12-04 07:00', '2026-12-04 10:30', '2026-12-04 14:00']
```

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific

## 5. MCP connection

```python
import anyio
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


stock = anyio.run(get_widget_a_stock)
print(f"Widget A stock: {stock}")
```

The code opens a streamable-HTTP session to the MCP server at `http://localhost:8765/mcp`, initialises it, calls the `lookup_inventory` tool with `product="Widget A"`, and prints the returned text.

**Result:** Widget A has 42 units in stock.

## 6. Research summary

Read together, the three sources present a short daily walk as a habit whose benefits reach several parts of health at once. Source 1 is the most specific about both duration and effect: a 30-minute daily walk improves cardiovascular health and lifts mood, so a single daily block of walking is described as serving the body and mood simultaneously. Source 2 concerns timing rather than length, reporting that walking after meals helps regulate blood sugar; on its own account, when a walk is placed in the day matters as much as whether it happens. Source 3 speaks to consistency, noting that regular walking is associated with better sleep quality, which points to a benefit that builds up over repeated walks rather than from any one outing. The common thread is that walking is repeatedly linked to improved outcomes — cardiovascular health and mood (Source 1), blood-sugar regulation after meals (Source 2), and sleep quality (Source 3) — and that the sources describe these as associations and improvements without quantifying how large the effects are or specifying a minimum duration beyond the 30 minutes named in Source 1.