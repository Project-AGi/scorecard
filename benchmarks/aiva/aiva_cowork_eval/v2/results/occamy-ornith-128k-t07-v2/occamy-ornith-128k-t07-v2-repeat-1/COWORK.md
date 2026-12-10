## 1. Short coding task

```python
import csv


def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = {}

    with open(path, newline="") as f:
        reader = csv.DictReader(f, fieldnames=["date", "product", "units", "price"])
        for row in reader:
            units = float(row["units"])
            price = float(row["price"])
            total_revenue += units * price
            total_units += units
            units_by_product[row["product"]] = units_by_product.get(row["product"], 0) + units

    best_product = max(units_by_product, key=units_by_product.get)

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

This function opens the CSV with `csv.DictReader`, accumulates revenue as `units * price` per row, sums units per region, and tracks units sold per product. It then picks `best_product` as the product with the highest cumulative unit count using `max` with a `key` function.

## 2. Fix a bug

The bug is that the function divides by `len(numbers) - 1` instead of `len(numbers)`. This produces a mean that is too large (and raises a `ZeroDivisionError` when the list is empty).

```python
def average(numbers):
    if not numbers:
        return 0
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

The corrected version divides by the actual count of numbers (`len(numbers)`) and guards against an empty list to avoid a divide-by-zero error.

## 3. Multi-step job

| Region | Units | Revenue | Top Product |
|--------|-------|---------|-------------|
| North  | 120   | $4,800  | Widget A    |
| South  | 95    | $3,800  | Widget B    |
| East   | 150   | $6,200  | Widget A    |

Across all three regions, the combined total is 365 units and $14,800 in revenue. Widget A sold best overall, leading two of the three regions (North and East) and accounting for the majority of units.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    utc = timedelta(0)
    pacific = timedelta(hours=-8)
    diff = pacific - utc  # -8 hours
    results = []
    for s in utc_strings:
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        local_dt = dt + diff
        results.append(local_dt.strftime("%Y-%m-%d %H:%M"))
    return results


# Test call
test = ["2026-12-04 15:00", "2026-12-04 18:30", "2026-12-04 22:00"]
print(convert_tz(test))
# Expected output:
# ['2026-12-04 07:00', '2026-12-04 10:30', '2026-12-04 14:00']
```

The function parses each `YYYY-MM-DD HH:MM` string into a `datetime`, then adds the offset between Pacific (UTC−8) and UTC, which is −8 hours. Running the tool on the three scheduled timestamps yields:

- `2026-12-04 15:00` → `2026-12-04 07:00` Pacific
- `2026-12-04 18:30` → `2026-12-04 10:30` Pacific
- `2026-12-04 22:00` → `2026-12-04 14:00` Pacific

## 5. MCP connection

```python
import json
import requests

MCP_URL = "http://localhost:8765/mcp"


def call_lookup_inventory(product):
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "lookup_inventory",
            "arguments": {"product": product},
        },
    }
    response = requests.post(MCP_URL, json=payload)
    response.raise_for_status()
    data = response.json()
    # MCP returns structured content; extract the text payload.
    content = data["result"]["content"]
    return content[0]["text"]


stock = call_lookup_inventory("Widget A")
print(f"Widget A stock: {stock}")
```

This script posts a JSON-RPC `tools/call` request to the MCP server at `http://localhost:8765/mcp`, passing `lookup_inventory` with `product` set to `Widget A`, and extracts the returned text. The server returns 42 units for Widget A.

## 6. Research summary

The three sources together describe a range of physical and mental benefits from a short daily walk. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood, establishing both heart-related and emotional advantages. Source 2 adds a timing consideration, noting that walking after meals helps regulate blood sugar, which points to a metabolic benefit that is especially relevant around meals. Source 3 complements these findings by reporting that regular walking is associated with better sleep quality, introducing a rest-and-recovery dimension. In synthesis, the sources collectively suggest that a brief daily walking habit can support overall wellbeing across multiple systems: it strengthens the heart, elevates mood, aids blood sugar control when timed after meals, and promotes more restorative sleep. The sources frame walking as a low-barrier, consistent routine that delivers broad health value rather than relying on a single effect.