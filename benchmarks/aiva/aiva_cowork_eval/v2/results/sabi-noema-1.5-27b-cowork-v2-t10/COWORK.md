## 1. Short coding task

```python
import csv
from collections import defaultdict

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = defaultdict(int)

    with open(path, newline="") as csv_file:
        reader = csv.DictReader(csv_file)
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

This function reads each CSV row, accumulates revenue and unit totals, tracks units by product, and returns the product with the largest tracked unit count.

## 2. Fix a bug

The bug is that the function divides by `len(numbers) - 1` instead of `len(numbers)`, which makes the average incorrect and also breaks the single-number case.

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

| region | units | revenue | top product |
|---|---:|---:|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

Total units sold across all regions were 365, and total revenue was $14,800. Widget A sold best overall, as it was the top product in the North and East regions.

## 4. Build a tool

```python
def convert_tz(utc_strings):
    def is_leap(year):
        return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)

    def days_in_month(year, month):
        if month == 2:
            return 29 if is_leap(year) else 28
        if month in [4, 6, 9, 11]:
            return 30
        return 31

    converted = []
    for value in utc_strings:
        date_part, time_part = value.split(" ")
        year, month, day = (int(part) for part in date_part.split("-"))
        hour, minute = (int(part) for part in time_part.split(":"))

        hour -= 8
        if hour < 0:
            hour += 24
            day -= 1

        while day < 1:
            month -= 1
            if month < 1:
                month = 12
                year -= 1
            day = days_in_month(year, month)

        converted.append(f"{year:04d}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}")

    return converted
```

Test call:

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
    async with streamablehttp_client("http://localhost:13521/mcp") as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool("lookup_inventory", {"product": "Widget A"})
            print(result.content[0].text)

asyncio.run(main())
```

The MCP lookup returned 42 units for Widget A.

## 6. Research summary

The three sources together present a daily walk as a simple habit with several health-related benefits. Source 1 says that a 30-minute walk each day can improve cardiovascular health and can also lift mood. This is important because it frames walking as a brief, regular activity that may support both the body and emotional well-being. Source 2 adds a meal-related benefit by noting that walking after meals helps regulate blood sugar. That makes the habit especially practical, since it can be tied to an existing part of the day rather than added as a separate exercise session. Source 3 extends the benefit to rest by stating that regular walking is associated with better sleep quality. This suggests that the value of walking may continue beyond the immediate walk and into the quality of nightly recovery. Overall, the sources support a consistent picture: a short daily walk may help cardiovascular health, mood, blood sugar regulation, and sleep. The shared idea is that a small, repeatable routine can have broad everyday benefits.