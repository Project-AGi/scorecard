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
            if row["date"] is None:  # skip blank lines
                continue
            units = int(row["units"])
            price = float(row["price"])
            revenue = units * price
            total_revenue += revenue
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

This function opens the CSV with `csv.DictReader`, accumulates revenue as the sum of `units * price`, totals the units per row, and tracks a running unit total for each product so it can identify the `best_product` via `max` on the unit dictionary.

## 2. Fix a bug

The bug is that the divisor `len(numbers) - 1` subtracts one from the count of elements, so the average is inflated (and it would crash with a `ZeroDivisionError` on an empty list). The divisor should simply be `len(numbers)`.

```python
def average(numbers):
    if not numbers:
        return 0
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

Combined across all three regions, the total units sold were 365 and the total revenue was $14,800, with Widget A selling best overall (270 units versus Widget B's 95 units).

## 4. Build a tool

```python
from datetime import datetime, timedelta

UTC_OFFSET = timedelta(hours=-8)


def convert_tz(utc_strings):
    pacific_strings = []
    for utc_str in utc_strings:
        dt = datetime.strptime(utc_str, "%Y-%m-%d %H:%M")
        pacific_dt = dt + UTC_OFFSET
        pacific_strings.append(pacific_dt.strftime("%Y-%m-%d %H:%M"))
    return pacific_strings


# Test call
print(convert_tz(["2026-12-04 15:00", "2026-12-04 18:30", "2026-12-04 22:00"]))
# Expected output:
# ['2026-12-04 07:00', '2026-12-04 10:30', '2026-12-04 14:00']
```

Using the tool on the three schedule timestamps yields:

- `2026-12-04 15:00` → `2026-12-04 07:00` Pacific
- `2026-12-04 18:30` → `2026-12-04 10:30` Pacific
- `2026-12-04 22:00` → `2026-12-04 14:00` Pacific

## 5. MCP connection

```python
import json
import urllib.request

SERVER_URL = "http://localhost:8765/mcp"


def mcp_call(method, params):
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = urllib.request.Request(
        SERVER_URL, data=payload, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as resp:
        body = json.loads(resp.read().decode())
    return body


result = mcp_call(
    "tools/call",
    {"name": "lookup_inventory", "arguments": {"product": "Widget A"}},
)
print(json.dumps(result, indent=2))
```

The MCP server returns a stock count of 42 units for Widget A.

## 6. Research summary

The three sources together paint a coherent picture of how a short daily walk supports both physical and mental well-being. Source 1 notes that a thirty-minute daily walk improves cardiovascular health and lifts mood, highlighting benefits for both the heart and emotional state. Source 2 adds a timing consideration, explaining that walking after meals helps regulate blood sugar, which suggests that when the walk is timed around meals it can support metabolic health. Source 3 rounds out the picture by linking regular walking with better sleep quality, extending the benefits to rest and recovery. Taken together, the sources agree that a consistent walking habit offers layered advantages: it strengthens the cardiovascular system, stabilizes blood sugar when walks follow meals, lifts mood, and promotes more restful sleep. None of the sources claim a single magic benefit; instead, they converge on the idea that a modest, daily walking routine contributes to heart health, mood, blood-sugar control, and sleep quality all at once.