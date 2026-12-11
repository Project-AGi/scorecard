## 1. Short coding task

```python
import csv

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = {}

    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            product = row["product"]
            units = int(row["units"])
            price = float(row["price"])

            total_revenue += units * price
            total_units += units
            units_by_product[product] = units_by_product.get(product, 0) + units

    best_product = max(units_by_product, key=units_by_product.get) if units_by_product else None

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

The function reads each CSV row, accumulates revenue and unit totals, and tracks units by product. It then selects the product with the highest total units as `best_product`.

## 2. Fix a bug

The bug is that the function divides by `len(numbers) - 1`, which uses one fewer count than the actual number of items. The denominator should be `len(numbers)`.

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

The three regions sold 365 units for total revenue of $14,800. Widget A sold best overall.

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

```python
print(convert_tz(["2026-12-04 15:00"]))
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
    async with streamablehttp_client("http://localhost:13521/mcp") as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(
                "lookup_inventory",
                {"product": "Widget A"},
            )
            print(result.content[0].text)

asyncio.run(main())
```

Widget A has 42 units in stock.

## 6. Research summary

The three sources describe several benefits associated with a short daily walking routine. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood, which suggests that even a brief, regular walk can support heart-related health and emotional well-being. Source 2 adds that walking after meals helps regulate blood sugar, indicating that the timing of the walk may be relevant to metabolic effects. Source 3 reports that regular walking is associated with better sleep quality, so the routine may also support rest. Taken together, the notes point to cardiovascular, mood, blood sugar, and sleep-related benefits. They do not specify exact doses beyond a 30-minute daily walk, and they do not claim that walking cures any condition. The overall synthesis is that a short daily walk, particularly when done regularly and after meals, is linked in these sources to improved cardiovascular health, better mood, steadier blood sugar regulation, and higher-quality sleep. The summary remains limited to the stated associations and benefits.