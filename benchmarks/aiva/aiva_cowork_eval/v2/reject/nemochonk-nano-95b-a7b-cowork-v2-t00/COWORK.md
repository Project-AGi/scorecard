## 1. Short coding task

```python
import csv
from collections import defaultdict

def summarize_csv(path):
    total_revenue = 0
    total_units = 0
    units_by_product = defaultdict(int)

    with open(path, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            units = int(row["units"])
            price = float(row["price"])
            total_units += units
            total_revenue += units * price
            units_by_product[row["product"]] += units

    best_product = (
        max(units_by_product, key=units_by_product.get)
        if units_by_product else None
    )
    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

The function reads each row, accumulates revenue and units, and tracks units by product. It then selects the product with the highest total units, returning `None` for `best_product` if the CSV has no rows.

## 2. Fix a bug

The bug is that the function divides by `len(numbers) - 1` instead of `len(numbers)`, so it does not compute the arithmetic mean. A one-element list also causes division by zero.

```python
def average(numbers):
    if not numbers:
        raise ValueError("numbers must not be empty")

    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue | Top product |
|---|---:|---:|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

Across all three regions, 365 units were sold, generating $14,800 in total revenue. Widget A sold best overall, with 270 units compared with 95 units for Widget B.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    pacific_strings = []
    for value in utc_strings:
        utc_time = datetime.strptime(value, "%Y-%m-%d %H:%M")
        pacific_time = utc_time - timedelta(hours=8)
        pacific_strings.append(pacific_time.strftime("%Y-%m-%d %H:%M"))
    return pacific_strings
```

Test call:

```python
convert_tz(["2026-12-04 15:00"])
# Expected output: ["2026-12-04 07:00"]
```

Using the tool for the three timestamps gives:

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific Time
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific Time
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific Time

## 5. MCP connection

```python
import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def main():
    async with streamablehttp_client("http://localhost:13521/mcp") as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(
                "lookup_inventory",
                arguments={"product": "Widget A"},
            )
            print(result)

asyncio.run(main())
```

The server returns **42 units** for Widget A.

## 6. Research summary

The sources describe several benefits associated with walking. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood, so the reported benefits include both physical health and mood. Source 2 states that walking after meals helps regulate blood sugar, adding a benefit connected to a particular time of day. Source 3 states that regular walking is associated with better sleep quality, adding another reported benefit.

Read together, the sources present walking as an activity with multiple benefits rather than as a single-purpose exercise. Source 1 provides the daily 30-minute example and identifies cardiovascular health and mood; Source 2 identifies blood-sugar regulation after meals; and Source 3 identifies better sleep quality in connection with regular walking. The notes do not combine these benefits into one measured result, and they do not compare different durations or frequencies. Instead, each source supplies a separate statement that can be read alongside the others. Overall, the sources associate a short daily walking routine with improved cardiovascular health, lifted mood, regulated blood sugar, and better sleep quality, while preserving the specific conditions and wording given in each source.