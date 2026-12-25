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

This function reads each CSV row, accumulates total revenue and units, and tracks units by product. It then selects the product with the highest accumulated unit count as `best_product`.

## 2. Fix a bug

The bug is that the denominator is `len(numbers) - 1`, which is off by one and also fails for a one-element list. The corrected script divides by `len(numbers)`.

```python
def average(numbers):
    if not numbers:
        raise ValueError("average of an empty list is undefined")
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

def convert_tz(utc_strings):
    pacific_offset = timedelta(hours=-8)
    return [
        (datetime.strptime(s, "%Y-%m-%d %H:%M") + pacific_offset).strftime("%Y-%m-%d %H:%M")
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
    async with streamablehttp_client("http://localhost:13521/mcp") as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(
                "lookup_inventory",
                {"product": "Widget A"},
            )
            print(result)

asyncio.run(main())
```

The stock count for Widget A is 42 units.

## 6. Research summary

The three sources describe several specific benefits associated with a short daily walk. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood, suggesting that even a modest daily routine can support both physical and emotional well-being. Source 2 adds that walking after meals helps regulate blood sugar, which indicates that the timing of the walk may matter for metabolic effects. Source 3 notes that regular walking is associated with better sleep quality, implying that consistent daily movement may also support rest. Taken together, the sources point to a pattern in which a brief daily walk is linked to cardiovascular improvement, mood enhancement, blood-sugar regulation, and better sleep. Each cited source contributes one distinct benefit, and the combined picture is that a short daily walk may be useful in multiple areas. These benefits are presented as separate observations from the three sources, and the summary does not add claims beyond what the sources state.