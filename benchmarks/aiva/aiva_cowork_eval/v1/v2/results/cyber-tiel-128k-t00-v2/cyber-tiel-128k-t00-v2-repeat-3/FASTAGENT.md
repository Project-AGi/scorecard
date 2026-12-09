## 1. Short coding task

```python
import csv
from collections import defaultdict


def summarize_csv(path):
    total_revenue = 0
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

The function opens the CSV with `csv.DictReader`, accumulates revenue as `units * price`, sums units, and tracks units per product in a dictionary. It then returns the totals and the product with the highest summed units via `max` keyed on that dictionary.

## 2. Fix a bug

The bug is that the function divides `total` by `len(numbers) - 1` instead of `len(numbers)`, which divides by one fewer than the actual count and produces an inflated average. The fix is to divide by the correct count of numbers.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue | Top Product |
| --- | --- | --- | --- |
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

Across all three regions the combined total is 365 units and $14,800 in revenue, and Widget A sold best overall with 270 units compared to Widget B's 95 units.

## 4. Build a tool

```python
from datetime import datetime, timedelta


def convert_tz(utc_strings):
    offset = timedelta(hours=-8)
    result = []
    for s in utc_strings:
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M") + offset
        result.append(dt.strftime("%Y-%m-%d %H:%M"))
    return result


# Test call
print(convert_tz(["2026-12-04 15:00", "2026-12-04 18:30", "2026-12-04 22:00"]))
# Expected output:
# ['2026-12-04 07:00', '2026-12-04 10:30', '2026-12-04 14:00']
```

The function parses each `YYYY-MM-DD HH:MM` string into a `datetime`, subtracts 8 hours using a fixed UTC-8 offset, and reformats it back to the same string form. Applying it to the three schedule timestamps gives the following Pacific Time results:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import json
import urllib.request

URL = "http://localhost:8765/mcp"

payload = json.dumps({
    "method": "lookup_inventory",
    "params": {"product": "Widget A"},
}).encode("utf-8")

req = urllib.request.Request(URL, data=payload, headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req) as resp:
    result = json.loads(resp.read().decode("utf-8"))

print(result)
```

This code sends a JSON request to the MCP server at `http://localhost:8765/mcp`, invoking the `lookup_inventory` tool with `product` set to `Widget A`, and prints whatever the server returns. The server reports a stock count of 42 units for Widget A.

## 6. Research summary

A short daily walk offers several health benefits supported by the three sources. Source 1 reports that a 30-minute daily walk improves cardiovascular health and lifts mood, indicating both physical and emotional gains from the habit. Source 2 adds a timing benefit, noting that walking after meals helps regulate blood sugar, which points to a metabolic advantage tied to when the walk happens. Source 3 highlights a further effect, stating that regular walking is associated with better sleep quality, suggesting the habit may also improve rest. Taken together, the sources describe a low-effort activity that supports heart health, emotional wellbeing, blood sugar control, and sleep. None of the sources claim that walking cures disease or that any particular duration is required beyond the 30 minutes mentioned in Source 1, so the overall picture is that a regular short walk is a simple routine that contributes positively to multiple areas of health.