## 1. Short coding task

```python
import csv
from collections import defaultdict

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = defaultdict(int)

    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            units = int(row["units"])
            price = float(row["price"])
            product = row["product"]

            total_units += units
            total_revenue += units * price
            units_by_product[product] += units

    best_product = max(units_by_product, key=units_by_product.get) if units_by_product else None

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

This function reads each CSV row, accumulates total units and revenue, and tracks units by product. It then selects the product with the highest total units as `best_product`.

## 2. Fix a bug

The bug is that the divisor uses `len(numbers) - 1`, which makes the average too large for non-empty lists. The corrected script divides by `len(numbers)`.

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

Total units were 365 and total revenue was $14,800. Widget A sold best overall, as it was the top product in the North and East regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta

PACIFIC_OFFSET = timedelta(hours=-8)

def convert_tz(utc_strings):
    return [
        (datetime.strptime(s, "%Y-%m-%d %H:%M") + PACIFIC_OFFSET).strftime("%Y-%m-%d %H:%M")
        for s in utc_strings
    ]
```

Test call:

```python
convert_tz(["2026-12-04 15:00"])
# Expected output: ["2026-12-04 07:00"]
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
    async with streamablehttp_client("http://localhost:8765/mcp") as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(
                "lookup_inventory",
                {"product": "Widget A"},
            )
            print(result.content[0].text)

asyncio.run(main())
```

The stock count for Widget A is 42 units.

## 6. Research summary

The three sources describe benefits of a short daily walk. Source 1 says a 30-minute daily walk improves cardiovascular health and lifts mood. This means the sources connect a brief daily walk with heart-related health and with a positive mood effect. Source 2 says walking after meals helps regulate blood sugar. This adds a meal-related benefit, because the source specifically identifies walking after meals as helpful for blood sugar regulation. Source 3 says regular walking is associated with better sleep quality. This adds a sleep-related benefit, because the source links regular walking with better sleep. Taken together, the sources support a short daily walk as a practice that may improve cardiovascular health, lift mood, help regulate blood sugar when done after meals, and be associated with better sleep quality. The sources do not provide additional details about distance, pace, exact timing, or population, so the summary limits itself to the stated benefits. The overall picture is that a short daily walk has multiple health-related benefits across cardiovascular, mood, blood sugar, and sleep domains.