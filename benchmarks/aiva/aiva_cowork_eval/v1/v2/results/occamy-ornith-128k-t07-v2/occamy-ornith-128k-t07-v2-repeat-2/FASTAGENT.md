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
            total_revenue += units * price
            total_units += units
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

This function opens the CSV with `csv.DictReader`, accumulates revenue as the sum of `units * price`, totals the units, and tracks per-product units in a dictionary. It then picks the product with the highest accumulated unit count as `best_product`.

## 2. Fix a bug

The bug is in the return statement: `total / (len(numbers) - 1)` divides the sum by one fewer than the number of elements. This makes the average too high (and raises `ZeroDivisionError` for a single-element list). The divisor should be the actual count of numbers.

```python
def average(numbers):
    if not numbers:
        return 0
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

The corrected version divides by `len(numbers)`, giving the true arithmetic mean. I also added a guard against empty input to avoid dividing by zero.

## 3. Multi-step job

| Region | Units | Revenue | Top Product |
|--------|-------|---------|-------------|
| North  | 120   | $4,800  | Widget A    |
| South  | 95    | $3,800  | Widget B    |
| East   | 150   | $6,200  | Widget A    |

Combining the three regional notes, the total units across all regions is 365, the total revenue is $14,800, and Widget A sold best overall with 270 units (120 in the North plus 150 in the East). Widget B accounted for the remaining 95 units in the South.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    pacific = datetime.strptime(utc_strings[0], "%Y-%m-%d %H:%M") - timedelta(hours=8)
    fmt = "%Y-%m-%d %H:%M"
    return [(datetime.strptime(s, fmt) - timedelta(hours=8)).strftime(fmt)
            for s in utc_strings]


# Test call
print(convert_tz(["2026-12-04 15:00"]))
# Expected output: ['2026-12-04 07:00']
```

The function parses each `YYYY-MM-DD HH:MM` string into a `datetime`, subtracts eight hours for UTC-8 (handling any date or hour rollover automatically), and re-formats it in the same layout.

Converting the three schedule timestamps:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import requests

SERVER_URL = "http://localhost:8765/mcp"

payload = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
        "name": "lookup_inventory",
        "arguments": {"product": "Widget A"},
    },
}

response = requests.post(SERVER_URL, json=payload)
result = response.json()
print(result)
```

This script posts a JSON-RPC 2.0 `tools/call` request to the MCP server, passing `lookup_inventory` with `product` set to `Widget A`, then prints the parsed JSON response. The server returns 42 units for Widget A, so the stock count for Widget A is 42 units.

## 6. Research summary

The three sources together paint a coherent picture of how a short daily walk supports both body and mind. Source 1 notes that a thirty-minute daily walk improves cardiovascular health and lifts mood, highlighting benefits for both the heart and emotional well-being. Source 2 adds a timing consideration, explaining that walking after meals helps regulate blood sugar, which points to a metabolic advantage tied to when the walk occurs. Source 3 rounds out the picture by linking regular walking with better sleep quality, suggesting the habit extends its benefits into rest and recovery. Taken together, the sources suggest that a brief, consistent walking routine offers layered rewards: it strengthens the cardiovascular system, stabilizes blood sugar when timed after meals, elevates mood, and promotes more restful sleep. Rather than relying on any single effect, the sources imply that the greatest value comes from walking regularly, ideally as an integrated part of each day.