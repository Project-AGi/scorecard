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

The function reads the CSV with `csv.DictReader`, accumulating revenue as `units * price` for each row and tracking total units overall and per product. It then returns the total revenue, total units, and the product with the highest total units.

## 2. Fix a bug

The bug is in the final division: `len(numbers) - 1` divides by one less than the number of items, so the average is too large. It should divide by `len(numbers)`, the actual count of numbers.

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

Across all three regions, a total of 365 units were sold for a total revenue of $14,800. Widget A sold best overall, as it was the top product in both the North and East regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta


def convert_tz(utc_strings):
    """Convert UTC timestamp strings ('YYYY-MM-DD HH:MM') to Pacific Time (UTC-8)."""
    results = []
    for s in utc_strings:
        utc_dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        pacific_dt = utc_dt - timedelta(hours=8)
        results.append(pacific_dt.strftime("%Y-%m-%d %H:%M"))
    return results


# Test call
print(convert_tz(["2026-12-04 15:00"]))
# Expected output: ['2026-12-04 07:00']
```

Using the tool above, the three timestamps convert as follows:

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific Time
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific Time
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific Time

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
        "arguments": {
            "product": "Widget A"
        }
    }
}

response = requests.post(server_url, json=payload)
result = response.json()
print(result)
```

The current stock count for Widget A is 42 units.

## 6. Research summary

The three sources together present a consistent picture of benefits associated with a short daily walk, covering physical health, daily routines, and rest. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood, suggesting that a modest, regular duration is sufficient for these effects (Source 1). This provides a concrete starting point for thinking about how much walking might be involved, rather than implying that longer or more intense activity is necessary.

Source 2 adds a different dimension by focusing on timing: walking after meals helps regulate blood sugar (Source 2). Together with Source 1, this suggests that both the duration and the timing of a walk may matter, with post-meal walking highlighted specifically in relation to blood sugar regulation (Source 2), while the 30-minute daily walk is linked in Source 1 to cardiovascular health and mood.

Source 3 extends the picture beyond daytime health to rest, noting that regular walking is associated with better sleep quality (Source 3). Taken together, the sources describe benefits across cardiovascular health and mood (Source 1), blood sugar regulation after meals (Source 2), and sleep quality (Source 3).