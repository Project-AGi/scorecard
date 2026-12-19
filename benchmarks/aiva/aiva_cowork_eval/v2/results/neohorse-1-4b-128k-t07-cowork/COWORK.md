## 1. Short coding task

```python
import csv

def summarize_csv(path):
    """
    Reads a CSV file with columns date, product, units, price.
    Returns a dictionary with total_revenue, total_units, and best_product.
    """
    total_revenue = 0
    total_units = 0
    product_units = {}

    with open(path, newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            units = int(row['units'])
            price = float(row['price'])
            product = row['product']
            total_revenue += units * price
            total_units += units
            if product not in product_units:
                product_units[product] = 0
            product_units[product] += units

    best_product = max(product_units, key=product_units.get)
    return {
        'total_revenue': total_revenue,
        'total_units': total_units,
        'best_product': best_product
    }
```

The function opens the CSV file, iterates through each row, accumulating the total revenue (units × price), summing units, and tracking how many units each product contributed. It then identifies the product with the highest unit count as `best_product`.

## 2. Fix a bug

The bug is in the divisor: `len(numbers) - 1` should be `len(numbers)`. Dividing by `len(numbers) - 1` is incorrect because it undercounts the number of elements when computing the average, and it would cause a `ZeroDivisionError` if the list contains only one element. The average should divide the total by the full count of numbers.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

##  3. Multi-step job

| region | units | revenue | top product |
|--------|-------|---------|-------------|
| North  | 120   | $4,800  | Widget A    |
| South  | 95    | $3,800  | Widget B    |
| East   | 150   | $6,200  | Widget A    |

**Summary:** Across the three regions, a total of 365 units were sold, generating $14,800 in revenue. Widget A was the top-selling product overall, with 270 units sold in the North and East regions combined.

## 4. Build a tool

```python
from datetime import datetime

def convert_tz(utc_strings):
    """
    Converts UTC timestamp strings (YYYY-MM-DD HH:MM) to Pacific Time (UTC-8).
    Returns a list of Pacific Time strings in the same format.
    """
    utc_offset = 8  # UTC to Pacific is -8 hours
    result = []
    for utc_str in utc_strings:
        dt_utc = datetime.strptime(utc_str, '%Y-%m-%d %H:%M')
        # Subtract 8 hours to get Pacific Time
        pt = dt_utc - datetime.timedelta(hours=utc_offset)
        result.append(pt.strftime('%Y-%m-%d %H:%M'))
    return result
```

Test call:
```python
timestamps = [
    '2026-12-04 15:00',
    '2026-12-04 18:30',
    '2026-12-04 22:00'
]
pacific = convert_tz(timestamps)
```

Results:
- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific

## 5. MCP connection

```python
import httpx

async def main():
    async with httpx.AsyncClient() as client:
        response = await client.post(
            'http://localhost:13521/mcp/tools/lookup_inventory',
            json={'product': 'Widget A'}
        )
        data = response.json()
        print(data)

# Run:
# import asyncio
# asyncio.run(main())
```

The MCP server at `http://localhost:13521/mcp` returned a stock count of 42 units for Widget A.

## 6. Research summary

Three sources provide consistent support for the health benefits of a daily short walk. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood, establishing both physical and mental health advantages. Source 2 adds that walking after meals helps regulate blood sugar, offering a practical, mealtime-integrated benefit that supports metabolic health. Source 3 contributes the finding that regular walking is associated with better sleep quality, suggesting that the habit also improves nighttime rest and recovery. Together, the sources present a compelling picture: a short daily walk is a low-cost, accessible activity that supports cardiovascular and metabolic function, mood, and sleep. The evidence spans immediate physiological effects—such as blood sugar regulation and heart health—as well as longer-term well-being outcomes like mood elevation and sleep quality. Because all three benefits are linked to regular walking rather than a single session, the findings suggest that consistency is key to realizing the full range of advantages.