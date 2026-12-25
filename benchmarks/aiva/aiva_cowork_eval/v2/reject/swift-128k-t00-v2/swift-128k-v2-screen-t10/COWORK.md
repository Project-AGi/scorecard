## 1. Short coding task

```python
import csv

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    product_units = {}

    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            units = int(row["units"])
            price = float(row["price"])
            product = row["product"]

            total_revenue += units * price
            total_units += units
            product_units[product] = product_units.get(product, 0) + units

    best_product = max(product_units, key=product_units.get) if product_units else None

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

The function reads each CSV row, accumulates total revenue and total units, and tracks total units per product. It then selects the product with the highest accumulated unit count as `best_product`.

## 2. Fix a bug

The bug is that the function divides by `len(numbers) - 1` instead of the actual number of items, so the average is computed using the wrong denominator. The corrected script divides the total by `len(numbers)`.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| region | units | revenue | top product |
|---|---:|---:|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

Total units were 365 and total revenue was $14,800. Widget A sold best overall.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    pacific_offset = timedelta(hours=-8)
    return [
        (datetime.strptime(s, "%Y-%m-%d %H:%M") + pacific_offset).strftime("%Y-%m-%d %H:%M")
        for s in utc_strings
    ]
```

Test call and expected output:

```python
>>> convert_tz(["2026-12-04 15:00"])
['2026-12-04 07:00']
```

Converted timestamps:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import anyio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def main():
    url = "http://localhost:13521/mcp"
    async with streamablehttp_client(url) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(
                "lookup_inventory",
                {"product": "Widget A"},
            )
            print(result)

anyio.run(main)
```

The stock count for Widget A is 42 units.

## 6. Research summary

The three sources describe benefits associated with a short daily walk. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood. This means the first source supports two specific outcomes: better cardiovascular health and improved mood from a daily walk of that length. Source 2 states that walking after meals helps regulate blood sugar. This adds a timing-specific benefit, connecting the act of walking after eating with blood sugar regulation. Source 3 states that regular walking is associated with better sleep quality. This extends the reported benefits to sleep, although it describes an association rather than a guaranteed effect. Together, the sources cover cardiovascular health, mood, blood sugar regulation, and sleep quality. They repeatedly connect walking with positive health-related outcomes, while the notes are limited to these specified effects and do not provide details beyond them. Within that scope, the sources support the idea that a short daily walk, particularly a 30-minute walk and walking after meals, may be beneficial for cardiovascular health, mood, blood sugar regulation, and sleep quality.