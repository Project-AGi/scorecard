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

The function reads the CSV row by row, accumulating revenue as `units * price` and total units, while also tracking units per product. It then returns the totals and selects the product with the highest accumulated units as `best_product`.

## 2. Fix a bug

The bug is dividing by `len(numbers) - 1` instead of `len(numbers)`. An average should be the sum divided by the number of values, so subtracting one gives the wrong result and causes a division by zero for a one-element list.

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

Across all three regions, the total is 365 units and $14,800 in revenue. Widget A sold best overall, as it was the top product in both the North and East regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    results = []
    for s in utc_strings:
        utc_dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        pacific_dt = utc_dt - timedelta(hours=8)  # UTC-8
        results.append(pacific_dt.strftime("%Y-%m-%d %H:%M"))
    return results
```

Test call:

```python
convert_tz(["2026-12-04 15:00"])
# Expected output: ["2026-12-04 07:00"]
```

Converted timestamps:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import requests

def main():
    response = requests.post(
        "http://localhost:13521/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "lookup_inventory",
                "arguments": {"product": "Widget A"},
            },
        },
        headers={"Content-Type": "application/json"},
        timeout=10,
    )
    response.raise_for_status()
    result = response.json()
    print(result)

if __name__ == "__main__":
    main()
```

The stock count for Widget A is 42 units.

## 6. Research summary

The three sources together suggest that a short daily walk may be beneficial in several areas of everyday health, although each source focuses on a distinct benefit. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood. This indicates a connection between a relatively brief period of walking each day and both heart-related health and mood, suggesting that the benefit described is not limited to physical fitness alone but also includes a positive effect on how a person feels. The duration specified in Source 1 is important, as it frames the benefit around a daily routine of thirty minutes rather than occasional or prolonged exercise.

Source 2 adds a different perspective by noting that walking after meals helps regulate blood sugar. This suggests that timing may matter as well as duration, with walks taken after meals presented as helpful for blood sugar regulation. Together with Source 1, this paints a picture of walking as a simple, repeatable habit that can be fitted into daily routines, such as after meals, rather than requiring a separate or intensive exercise programme.

Source 3 states that regular walking is associated with better sleep quality. The use of association here means the source links regular walking with improved sleep, without specifying a precise mechanism. Taken together, the three sources describe benefits across cardiovascular health and mood (Source 1), blood sugar regulation after meals (Source 2), and sleep quality (Source 3), presenting a short daily walk as a habit associated with several aspects of general wellbeing.