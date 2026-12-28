## 1. Short coding task

```python
import csv
from collections import defaultdict

def summarize_csv(path):
    product_units = defaultdict(int)
    total_revenue = 0.0
    total_units = 0

    with open(path, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            units = int(row["units"])
            price = float(row["price"])
            total_revenue += units * price
            total_units += units
            product_units[row["product"]] += units

    best_product = (
        max(product_units, key=product_units.get) if product_units else None
    )
    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

The function reads each row, accumulates revenue and units, and maintains a running unit total for each product. It then returns the overall totals and the product with the highest accumulated units.

## 2. Fix a bug

The function divides by `len(numbers) - 1` instead of `len(numbers)`, so it calculates the wrong denominator and can even divide by zero when the list contains one number.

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

Together, the three regions sold 365 units and generated $14,800 in revenue. Widget A sold best overall, with 270 units across the North and East regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    return [
        (
            datetime.strptime(timestamp, "%Y-%m-%d %H:%M")
            - timedelta(hours=8)
        ).strftime("%Y-%m-%d %H:%M")
        for timestamp in utc_strings
    ]
```

Test call:

```python
convert_tz(["2026-12-04 15:00"])
# Expected output: ['2026-12-04 07:00']
```

Applying the function to the three schedule timestamps gives:

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific Time
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific Time
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific Time

## 5. MCP connection

Using the Python MCP client SDK:

```python
import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

async def main():
    async with streamable_http_client("http://localhost:13521/mcp") as (read, write, _):
        async with ClientSession(read, write) as session:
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

Together, the three sources present a short daily walk as beneficial across several dimensions of health and wellbeing. Source 1 specifically describes a 30-minute daily walk as improving cardiovascular health and lifting mood, so it supports the idea that regular walking can benefit both cardiovascular health and mood. Source 2 adds a meal-related benefit: walking after meals helps regulate blood sugar. This makes the timing of a walk relevant, while the source does not claim additional effects. Source 3 states that regular walking is associated with better sleep quality, contributing another benefit linked to consistency. The sources therefore collectively support the value of a brief daily walking routine, whether taken for 30 minutes, after meals, or as part of regular walking. They do not provide comparative evidence, numerical sleep or blood-sugar outcomes, or a basis for choosing among these routines. Their common message is narrower but clear: walking improves cardiovascular health and mood, helps regulate blood sugar after meals, and is associated with better sleep quality.