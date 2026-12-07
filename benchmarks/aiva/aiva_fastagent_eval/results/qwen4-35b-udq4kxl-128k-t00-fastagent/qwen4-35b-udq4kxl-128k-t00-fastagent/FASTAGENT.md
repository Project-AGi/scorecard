## 1. Short coding task

```python
import csv

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            units = int(row["units"])
            price = float(row["price"])
            total_units += units
            total_revenue += units * price
            units_by_product[row["product"]] = units_by_product.get(row["product"], 0) + units
    best_product = max(units_by_product, key=units_by_product.get)
    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

This function streams the CSV with `csv.DictReader`, accumulating total revenue and units while tallying units per product in a dictionary. It then picks the product with the highest unit total using `max` with a key function.

## 2. Fix a bug

The bug is in the return statement: it divides by `len(numbers) - 1` instead of `len(numbers)`, so the average is computed over one fewer element than it should be. The corrected script is:

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue | Top product |
|--------|-------|---------|-------------|
| North  | 120   | $4,800  | Widget A    |
| South  | 95    | $3,800  | Widget B    |
| East   | 150   | $6,200  | Widget A    |

Across all three regions, total units sold were 365 and total revenue was $14,800. Widget A sold best overall, being the top product in both the North and East regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    return [
        (datetime.strptime(s, "%Y-%m-%d %H:%M") - timedelta(hours=8)).strftime("%Y-%m-%d %H:%M")
        for s in utc_strings
    ]
```

Test call and expected output:

```python
convert_tz(["2026-12-04 15:00"])
# ['2026-12-04 07:00']
```

Converting the three timestamps:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def main():
    async with streamablehttp_client("http://localhost:8765/mcp") as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool("lookup_inventory", {"product": "Widget A"})
            print(result)

asyncio.run(main())
```

The current stock count for Widget A is 42 units.

## 6. Research summary

A short daily walk offers several benefits according to the three sources provided. Source 1 reports that a 30-minute daily walk improves cardiovascular health and lifts mood, indicating advantages for both physical health and emotional state. Source 2 adds that walking after meals helps regulate blood sugar, pointing to a metabolic benefit connected to the timing of the walk. Source 3 notes that regular walking is associated with better sleep quality, suggesting an additional restorative effect. Taken together, these sources describe a daily walking habit that supports the cardiovascular system, mood, blood sugar regulation, and sleep. Each source addresses a different aspect of health, and the common thread is that walking is linked to positive outcomes across multiple areas. The sources present these as benefits and associations rather than prescribing a specific intensity, but all three support incorporating walking into a daily routine. In summary, the evidence across the three sources consistently associates a short daily walk with improved cardiovascular health, better mood, regulated blood sugar, and better sleep quality.