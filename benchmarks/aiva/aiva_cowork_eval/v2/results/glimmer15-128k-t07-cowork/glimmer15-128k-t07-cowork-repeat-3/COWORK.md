## 1. Short coding task

```python
import csv
from collections import defaultdict

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = defaultdict(int)

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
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

The function reads the CSV row by row, accumulating revenue as units multiplied by price and tracking units per product. It then returns the totals and selects the product with the highest total units as `best_product`.

## 2. Fix a bug

The bug is dividing by `len(numbers) - 1` instead of `len(numbers)`, which divides by one less than the number of values and inflates the average. The corrected script divides by the full count of numbers.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue | Top Product |
|---|---:|---:|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

In total, the three regions sold 365 units for $14,800 in revenue. Widget A sold best overall, as it was the top product in both the North and East regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    results = []
    for s in utc_strings:
        utc_dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        pacific_dt = utc_dt - timedelta(hours=8)
        results.append(pacific_dt.strftime("%Y-%m-%d %H:%M"))
    return results
```

The function parses each UTC timestamp, subtracts eight hours to convert from UTC to Pacific Time (UTC-8), and formats the result back in `YYYY-MM-DD HH:MM` form.

Test call:

```python
convert_tz(["2026-12-04 15:00"])
# Expected output: ["2026-12-04 07:00"]
```

Converted timestamps:

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific Time
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific Time
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific Time

## 5. MCP connection

```python
import requests

server_url = "http://localhost:13521/mcp"

# JSON-RPC call to the MCP server's lookup_inventory tool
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

The three sources together describe a short daily walk as beneficial across physical, metabolic, and daily-life dimensions, although each source focuses on a different aspect. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood, suggesting that a modest, regular duration is sufficient for these effects. Source 2 adds a meal-related benefit, noting that walking after meals helps regulate blood sugar, which complements the cardiovascular point in Source 1 by pointing to a specific time of day when walking may be especially useful. Source 3 reports that regular walking is associated with better sleep quality, extending the picture beyond daytime health and mood to rest at night. Taken together, the sources present walking not as a single-purpose activity but as a routine with several reported associations: improved cardiovascular health and mood (Source 1), help with blood sugar regulation after meals (Source 2), and better sleep quality (Source 3). The consistency across the sources is that the benefits described are linked to regularity — a daily walk in Source 1, walking after meals in Source 2, and regular walking in Source 3 — rather than to occasional or intense activity.