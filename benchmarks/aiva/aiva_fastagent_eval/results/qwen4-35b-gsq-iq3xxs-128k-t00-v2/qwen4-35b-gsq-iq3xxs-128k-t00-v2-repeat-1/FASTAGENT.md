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
        max(units_by_product, key=units_by_product.get) if units_by_product else None
    )

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

`csv.DictReader` maps each row to a dict keyed by the header names, so `units` and `price` can be read by name and cast to numbers; each row's `units * price` is added to `total_revenue` and `units` to `total_units`, while a `defaultdict` accumulates units per product. `max(..., key=units_by_product.get)` then picks the product with the highest unit total, and `None` is returned if the file had no data rows.

## 2. Fix a bug

**What is wrong:** the function divides the total by `len(numbers) - 1`, so it always divides by one fewer item than it summed — an off-by-one error that makes every average too large (and raises `ZeroDivisionError` on a single-element list). The divisor should simply be `len(numbers)`.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

Note that with this fix an empty list raises `ZeroDivisionError`; if that case must be handled, add an explicit guard before the division.

## 3. Multi-step job

| Region | Units | Revenue | Top product |
| --- | --- | --- | --- |
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

Across the three regions the notes total 365 units and $14,800 in revenue. Widget A sold best overall, being the top product in both North (120 units) and East (150 units) — 270 units combined — against Widget B's 95 units in South.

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

**Test call:**

```python
>>> convert_tz(["2026-12-04 00:30"])
['2026-12-03 16:30']
```

The test confirms the offset is applied correctly and that a time early enough in the UTC day rolls back to the previous calendar date.

**Conversions for the three schedule timestamps:**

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
    async with streamablehttp_client(SERVER_URL) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(
                "lookup_inventory", {"product": "Widget A"}
            )
            return result.content[0].text


if __name__ == "__main__":
    print("Widget A stock:", asyncio.run(get_widget_a_stock()))
```

The code opens a streamable-HTTP connection to the MCP server at `http://localhost:8765/mcp`, initialises a `ClientSession`, calls the `lookup_inventory` tool with `product` set to `"Widget A"`, and prints the returned text.

**Result:** the server reports a stock count of **42 units** for Widget A.

## 6. Research summary

The three sources agree that a short daily walk delivers benefits in several separate areas at once, and each source contributes a benefit the others do not mention. Source 1 gives the most concrete prescription — a 30-minute walk every day — and reports two outcomes from it: improved cardiovascular health and a lifted mood. That pairing is notable because it couples a physical benefit with an emotional one, so the walk is described as good for the body and for how a person feels. Source 2 shifts the emphasis from how long the walk is to when it happens, stating that walking after meals helps regulate blood sugar; on that account, the placement of the walk within the day is itself part of its value, and a walk taken as part of a meal routine contributes something measurable. Source 3 widens the picture again, reporting that regular walking is associated with better sleep quality. Taken together, the three sources describe benefits spanning cardiovascular health, mood, blood sugar regulation, and sleep, and they share a common thread of consistency: Source 1 specifies a daily 30-minute walk, Source 3 speaks of regular walking, and Source 2 attaches the walk to the recurring routine of meals. None of the three sources contradicts the others, and the claims are complementary rather than overlapping — Source 1 supplies the duration and the heart-and-mood benefits, Source 2 supplies the after-meal timing and the blood sugar effect, and Source 3 supplies the sleep association.