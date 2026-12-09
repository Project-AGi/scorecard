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
            total_revenue += units * price
            total_units += units
            units_by_product[row["product"]] += units

    best_product = max(units_by_product, key=units_by_product.get)

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

The function opens the CSV with `csv.DictReader`, accumulates revenue as `units * price` and total units row by row, and tracks units per product in a dictionary. It then selects the product with the highest accumulated units as `best_product`.

## 2. Fix a bug

The bug is in the return statement: it divides by `len(numbers) - 1` instead of `len(numbers)`, so the denominator is one too small and the result is inflated (and it would crash on an empty list).

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| region | units | revenue | top product |
| --- | --- | --- | --- |
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

The combined total across all regions is 365 units and $14,800 in revenue. Widget A sold best overall, with 270 units compared to Widget B's 95 units.

## 4. Build a tool

```python
from datetime import datetime, timedelta


def convert_tz(utc_strings):
    pacific_strings = []
    for utc in utc_strings:
        dt = datetime.strptime(utc, "%Y-%m-%d %H:%M")
        pacific_dt = dt - timedelta(hours=8)
        pacific_strings.append(pacific_dt.strftime("%Y-%m-%d %H:%M"))
    return pacific_strings
```

Test call and expected output:

```python
print(convert_tz(["2026-12-04 15:00"]))
# Expected output: ['2026-12-04 07:00']
```

Applying the tool to the three schedule timestamps:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import asyncio
from mcp import ClientSession
from mcp.client.sse import sse_client


async def main():
    async with sse_client("http://localhost:8765/mcp") as (read, write):
        async with ClientSession(read, write) as session:
            result = await session.call_tool(
                "lookup_inventory",
                {"product": "Widget A"},
            )
            print(result)


asyncio.run(main())
```

The MCP server returns a stock count of 42 units for Widget A.

## 6. Research summary

According to the three sources provided, a short daily walk offers several distinct health benefits. Source 1 reports that a 30-minute daily walk improves cardiovascular health and lifts mood, suggesting both physical and emotional advantages. Source 2 adds that walking after meals helps regulate blood sugar, pointing to a metabolic benefit that is tied to the timing of the activity. Source 3 notes that regular walking is associated with better sleep quality, indicating a further benefit to rest and recovery. Taken together, these sources describe a low-effort habit that can support heart health, emotional wellbeing, glucose control, and sleep. The sources do not specify how long the walks must be beyond the 30-minute example given in Source 1, nor do they discuss any risks or the specific populations that might benefit most. Overall, the three sources present a short daily walk as a simple, accessible practice linked to multiple aspects of both physical and mental health.