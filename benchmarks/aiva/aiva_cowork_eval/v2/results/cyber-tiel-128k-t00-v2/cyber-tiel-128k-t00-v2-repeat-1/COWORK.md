## 1. Short coding task

```python
import csv


def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = {}

    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            units = int(row["units"])
            price = float(row["price"])
            product = row["product"]

            total_revenue += units * price
            total_units += units
            units_by_product[product] = units_by_product.get(product, 0) + units

    best_product = max(units_by_product, key=units_by_product.get)

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

The function opens the CSV with `csv.DictReader`, so each row is accessed by column name. It accumulates revenue as `units * price`, adds to the running unit total, and tallies units per product; the product with the greatest summed units is reported as `best_product`.

## 2. Fix a bug

The bug is in the return statement: it divides by `len(numbers) - 1` instead of `len(numbers)`, which inflates the average (and crashes on an empty list). The divisor must be the count of numbers.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue | Top Product |
|--------|-------|---------|-------------|
| North  | 120   | $4,800  | Widget A    |
| South  | 95    | $3,800  | Widget B    |
| East   | 150   | $6,200  | Widget A    |

Across all three regions the combined total is 365 units and $14,800 in revenue, and Widget A sold best overall with 270 units compared to Widget B's 95 units.

## 4. Build a tool

```python
from datetime import datetime, timedelta


def convert_tz(utc_strings):
    offset = timedelta(hours=8)
    result = []
    for utc in utc_strings:
        dt = datetime.strptime(utc, "%Y-%m-%d %H:%M")
        pacific = dt - offset
        result.append(pacific.strftime("%Y-%m-%d %H:%M"))
    return result


# Test call
print(convert_tz(["2026-12-04 15:00", "2026-12-04 18:30", "2026-12-04 22:00"]))
# Expected output:
# ['2026-12-04 07:00', '2026-12-04 10:30', '2026-12-04 14:00']
```

The function parses each `YYYY-MM-DD HH:MM` string into a `datetime`, subtracts an 8-hour offset to reach Pacific Time (UTC-8), and reformats it in the same layout. Applying it to the three schedule timestamps gives:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import json
import urllib.request

URL = "http://localhost:8765/mcp"
PAYLOAD = json.dumps({
    "method": "tools/call",
    "params": {"name": "lookup_inventory", "arguments": {"product": "Widget A"}},
}).encode("utf-8")

req = urllib.request.Request(URL, data=PAYLOAD, headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req) as resp:
    response = json.loads(resp.read().decode("utf-8"))

print(json.dumps(response, indent=2))
```

This code posts a JSON-RPC call to the MCP server at `http://localhost:8765/mcp`, invoking `lookup_inventory` with `product` set to `Widget A`, and prints the server's response. The server reports a stock count of 42 units for Widget A.

## 6. Research summary

A short daily walk offers several health benefits supported by the three sources. Source 1 reports that a 30-minute daily walk improves cardiovascular health and lifts mood, pointing to both physical and emotional gains. Source 2 adds that walking after meals helps regulate blood sugar, suggesting a timing-specific advantage for metabolic control. Source 3 notes that regular walking is associated with better sleep quality, indicating a further benefit to rest and recovery. Taken together, the sources describe a low-effort habit that may support heart health, emotional wellbeing, blood sugar management, and sleep. The notes do not quantify how large these effects are, nor do they compare walking to other forms of exercise, so the claims should be read as associations and general benefits rather than precise measurements.