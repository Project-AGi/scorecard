## 1. Short coding task

```python
import csv
from collections import defaultdict


def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = defaultdict(int)

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            units = int(row["units"])
            price = float(row["price"])
            total_revenue += units * price
            total_units += units
            units_by_product[row["product"]] += units

    best_product = max(units_by_product, key=units_by_product.get) if units_by_product else None

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

The function reads the CSV row by row, accumulating total revenue as units multiplied by price and tracking units per product. It then returns those totals along with the product that accumulated the most units.

## 2. Fix a bug

The bug is in the final division: the code divides by `len(numbers) - 1` instead of `len(numbers)`, so it divides by one less than the number of values. This makes the average too large and causes a division by zero for a one-element list.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue | Top Product |
|---|---|---|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

Across all three regions, a total of 365 units were sold for $14,800 in revenue. Widget A sold best overall, as it was the top product in two of the three regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta


def convert_tz(utc_strings):
    """Convert UTC timestamp strings (YYYY-MM-DD HH:MM) to Pacific Time (UTC-8)."""
    results = []
    for s in utc_strings:
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        pacific = dt - timedelta(hours=8)
        results.append(pacific.strftime("%Y-%m-%d %H:%M"))
    return results
```

Test call:

```python
convert_tz(["2026-12-04 15:00"])
# Expected output: ['2026-12-04 07:00']
```

Converted timestamps:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main():
    url = "http://localhost:13521/mcp"
    async with streamablehttp_client(url) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool("lookup_inventory", {"product": "Widget A"})
            print(result)


asyncio.run(main())
```

The stock count for Widget A is 42 units.

## 6. Research summary

The three sources together present a consistent picture of benefits associated with a short daily walk, covering physical health, daily routine, and rest. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood, suggesting that even a modest, regular amount of walking is linked to both heart-related health and a positive effect on mood (Source 1). Source 2 adds a different angle by noting that walking after meals helps regulate blood sugar, which connects the timing of walking in the day to the regulation of blood sugar following eating (Source 2). Source 3 extends the picture beyond the immediate effects of a walk, stating that regular walking is associated with better sleep quality, indicating a possible benefit for rest as well as for health during the day (Source 3). Taken together, the sources describe benefits in three areas: cardiovascular health and mood from a 30-minute daily walk (Source 1), blood sugar regulation when walking after meals (Source 2), and better sleep quality associated with regular walking (Source 3).