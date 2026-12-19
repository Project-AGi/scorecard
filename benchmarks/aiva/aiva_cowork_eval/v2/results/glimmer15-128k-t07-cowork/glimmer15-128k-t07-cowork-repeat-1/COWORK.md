## 1. Short coding task

```python
import csv
from collections import defaultdict

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = defaultdict(int)

    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            units = int(row['units'])
            price = float(row['price'])
            total_revenue += units * price
            total_units += units
            units_by_product[row['product']] += units

    best_product = max(units_by_product, key=units_by_product.get) if units_by_product else None

    return {
        'total_revenue': total_revenue,
        'total_units': total_units,
        'best_product': best_product,
    }
```

The function reads the CSV row by row, accumulating revenue as `units * price` and total units, while tracking units per product in a dictionary. It then returns the totals and the product with the highest accumulated units as `best_product`.

## 2. Fix a bug

The bug is the denominator: `len(numbers) - 1` divides by one less than the number of values, so the average is too large. It should divide by `len(numbers)`.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue | Top Product |
|---|---|---|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

In total, the three regions sold 365 units for $14,800 in revenue. Widget A sold best overall, as it was the top product in two of the three regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    results = []
    for s in utc_strings:
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        pacific = dt - timedelta(hours=8)
        results.append(pacific.strftime("%Y-%m-%d %H:%M"))
    return results

# Test call
print(convert_tz(["2026-12-04 15:00"]))
# Expected output: ['2026-12-04 07:00']
```

The function parses each UTC timestamp, subtracts eight hours to convert from UTC to Pacific Time (UTC-8), and formats the result back in `YYYY-MM-DD HH:MM` form.

Converted timestamps:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import requests

server_url = "http://localhost:13521/mcp"

payload = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
        "name": "lookup_inventory",
        "arguments": {"product": "Widget A"},
    },
}

response = requests.post(server_url, json=payload)
result = response.json()
print(result)
```

The stock count for Widget A is 42 units.

## 6. Research summary

The three sources together describe several benefits associated with a short daily walk. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood. This suggests that a regular, moderate-length walk each day may support the heart and circulation, while also having a positive effect on mood. Source 2 adds a different, meal-related benefit: walking after meals helps regulate blood sugar. Together, Source 1 and Source 2 present walking not only as a general daily habit but also as a practice that can be timed around meals for an additional benefit related to blood sugar regulation.

Source 3 extends these findings to sleep, noting that regular walking is associated with better sleep quality. When considered alongside Source 1 and Source 2, this indicates that the benefits described are not limited to a single area of health. Instead, the sources point to cardiovascular health and mood (Source 1), blood sugar regulation after meals (Source 2), and sleep quality (Source 3) as three distinct areas in which walking is described as beneficial or associated with improvement.