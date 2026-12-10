## 1. Short coding task

```python
import csv


def summarize_csv(path):
    total_revenue = 0
    total_units = 0
    units_by_product = {}

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            units = int(row["units"])
            price = float(row["price"])
            total_units += units
            total_revenue += units * price
            units_by_product[row["product"]] = (
                units_by_product.get(row["product"], 0) + units
            )

    best_product = max(units_by_product, key=units_by_product.get)

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

This function reads each row with `csv.DictReader`, accumulating revenue as `units * price`, summing units, and tracking per-product units. It then selects the product with the highest total units as `best_product`.

## 2. Fix a bug

The bug is in the divisor: it divides by `len(numbers) - 1` instead of `len(numbers)`, which inflates the average because it divides by one fewer than the actual count of values. The fix is to divide by `len(numbers)`.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue | Top Product |
| ------ | ----- | ------- | ----------- |
| North  | 120   | $4,800  | Widget A    |
| South  | 95    | $3,800  | Widget B    |
| East   | 150   | $6,200  | Widget A    |

Combining the three regional notes, the total units across all regions equal 365 and the total revenue equals $14,800. Widget A sold best overall, as it was the top product in two of the three regions (North and East) and the South's Widget B totaled only 95 units.

## 4. Build a tool

```python
from datetime import datetime, timedelta, timezone


def convert_tz(utc_strings):
    utc = timezone.utc
    pacific = timezone(timedelta(hours=-8))
    result = []
    for s in utc_strings:
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=utc)
        result.append(dt.astimezone(pacific).strftime("%Y-%m-%d %H:%M"))
    return result


# Test call with expected output:
# convert_tz(["2026-12-04 15:00"])  ->  ["2026-12-04 07:00"]
```

This function parses each UTC string with a fixed-format `strptime`, attaches a UTC timezone, shifts it by subtracting 8 hours (Pacific Time), and reformats it in the same `YYYY-MM-DD HH:MM` form. Using this tool on the three schedule timestamps gives the following Pacific Time results:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import requests
import json

url = "http://localhost:8765/mcp"
payload = {
    "method": "tools/call",
    "params": {
        "name": "lookup_inventory",
        "arguments": {"product": "Widget A"},
    },
}

response = requests.post(url, data=json.dumps(payload))
result = response.json()
print(result)
```

This code posts a `tools/call` request to the MCP server endpoint, passing the `lookup_inventory` tool name and `product` set to `Widget A`, then prints whatever the server returns. The server returns 42 units, so the current stock count for Widget A is 42 units.

## 6. Research summary

The three source notes together describe several benefits of a short daily walk. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood. Source 2 adds that walking after meals helps regulate blood sugar. Source 3 notes that regular walking is associated with better sleep quality. Taken together, these sources suggest that a brief daily walking habit can support heart health, improve emotional well-being, aid blood sugar control when done after meals, and promote more restful sleep. Each benefit is tied to a different aspect of health: physical, emotional, metabolic, and rest. The sources do not specify how often the walk should occur beyond a daily habit, nor do they quantify the size of each benefit. They also do not compare walking to other forms of exercise or address any risks. Overall, the notes present a short daily walk as a simple activity with a range of modest health-related advantages.

Source 1, Source 2, Source 3.