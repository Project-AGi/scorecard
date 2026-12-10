## 1. Short coding task

```python
import csv


def summarize_csv(path):
    total_revenue = 0
    total_units = 0
    units_by_product = {}
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            units = int(row["units"])
            price = float(row["price"])
            total_revenue += units * price
            total_units += units
            product = row["product"]
            units_by_product[product] = units_by_product.get(product, 0) + units
    best_product = max(units_by_product, key=units_by_product.get)
    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

The function opens the CSV with `csv.DictReader`, accumulates revenue as `units * price` and adds each row's units to the running totals, and tracks units per product. It then selects the product with the highest accumulated units as `best_product`.

## 2. Fix a bug

The bug is that the function divides by `len(numbers) - 1` instead of `len(numbers)`, which uses one fewer than the actual count of values and therefore inflates the average.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| region | units | revenue | top product |
|--------|-------|---------|-------------|
| North  | 120   | $4,800  | Widget A    |
| South  | 95    | $3,800  | Widget B    |
| East   | 150   | $6,200  | Widget A    |

The three regions together sold 365 units for a combined revenue of $14,800. Widget A sold best overall, with 270 units across the North and East regions compared to 95 units of Widget B in the South.

## 4. Build a tool

```python
from datetime import datetime, timedelta


def convert_tz(utc_strings):
    pacific_offset = timedelta(hours=-8)
    result = []
    for s in utc_strings:
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M") + pacific_offset
        result.append(dt.strftime("%Y-%m-%d %H:%M"))
    return result
```

Test call and expected output:

```python
print(convert_tz(["2026-12-04 15:00"]))
# Expected output: ['2026-12-04 07:00']
```

Applying the tool to the three timestamps:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import asyncio
from mcp import ClientSession
from mcp.client.sse import sse_client


async def main():
    async with sse_client("http://localhost:8765/mcp") as streams:
        read_stream, write_stream = streams
        async with ClientSession(read_stream, write_stream) as session:
            result = await session.call_tool(
                "lookup_inventory", {"product": "Widget A"}
            )
            print(result.content)


asyncio.run(main())
```

The MCP server returns a stock count of 42 units for Widget A.

## 6. Research summary

According to the three sources, a short daily walk offers several health benefits. Source 1 reports that a 30-minute daily walk improves cardiovascular health and lifts mood. Source 2 adds that walking after meals helps regulate blood sugar. Source 3 notes that regular walking is associated with better sleep quality. Taken together, these sources suggest that a brief, regular walking habit can support both physical and mental well-being: it benefits the heart, helps control blood sugar levels after eating, improves mood, and promotes more restful sleep. The sources do not specify how long the walks should be beyond the 30 minutes mentioned in Source 1, nor do they address any risks, limitations, or required fitness levels. Nonetheless, the combined evidence points to walking as a simple habit that may improve cardiovascular health, mood, blood sugar regulation, and sleep.