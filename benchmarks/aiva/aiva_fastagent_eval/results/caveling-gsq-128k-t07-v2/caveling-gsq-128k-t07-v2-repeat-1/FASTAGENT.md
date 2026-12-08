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
    best_product = max(units_by_product, key=units_by_product.get) if units_by_product else None
    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

It reads each row, accumulates units and revenue (units × price), and tracks units per product, then picks the product with the highest total units.

## 2. Fix a bug

The bug is the divisor: `total / (len(numbers) - 1)` divides by one less than the number of elements, so the average is wrong (and it fails for an empty list). The corrected script:

```python
def average(numbers):
    if not numbers:
        return 0
    return sum(numbers) / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue | Top product |
|--------|-------|---------|-------------|
| North  | 120   | $4,800  | Widget A    |
| South  | 95    | $3,800  | Widget B    |
| East   | 150   | $6,200  | Widget A    |

Total units: 365 (120 + 95 + 150). Total revenue: $14,800 ($4,800 + $3,800 + $6,200). Widget A is the top product in two of the three regions (North and East), while Widget B leads only in South; the regional notes do not give per-product units, so a single overall best product cannot be computed exactly, but Widget A is the strongest overall signal.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    out = []
    for s in utc_strings:
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M") - timedelta(hours=8)
        out.append(dt.strftime("%Y-%m-%d %H:%M"))
    return out
```

Test call:

```python
convert_tz(["2026-12-04 15:00"])
# ["2026-12-04 07:00"]
```

Applied to the three timestamps:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import requests

def lookup_inventory(product):
    resp = requests.post(
        "http://localhost:8765/mcp",
        json={"tool": "lookup_inventory", "arguments": {"product": product}},
        headers={"Content-Type": "application/json"},
    )
    return resp.json()

print(lookup_inventory("Widget A"))
```

Per the server response given, the stock count for Widget A is 42 units.

## 6. Research summary

A short daily walk appears to offer several benefits, according to the three sources. Source 1 reports that a 30-minute daily walk improves cardiovascular health and lifts mood, linking regular walking to both physical and emotional well-being rather than only fitness. Source 2 adds a metabolic angle: walking after meals helps regulate blood sugar, suggesting the timing of the walk matters and that post-meal walking specifically supports glucose control. Source 3 extends the picture to sleep quality, noting that regular walking is associated with better sleep quality. Taken together, the sources describe a coherent pattern: daily walking supports cardiovascular health, mood, post-meal blood sugar regulation, and sleep quality. Source 1 supplies the core dose (30 minutes daily) and the dual cardiovascular/mood benefit; Source 2 refines when to walk (after meals) and the specific mechanism (blood sugar regulation); Source 3 adds a sleep-related benefit. None of the sources quantifies magnitude, so the claims should be read as associations/benefits rather than measured effect sizes, and no other benefits beyond cardiovascular health, mood, blood sugar regulation, and sleep quality are supported. In short, the three notes converge on short daily walks as a low-effort habit tied to health, mood, metabolism, and sleep, with the 30-minute daily dose and post-meal timing highlighted by Sources 1 and 2 respectively.