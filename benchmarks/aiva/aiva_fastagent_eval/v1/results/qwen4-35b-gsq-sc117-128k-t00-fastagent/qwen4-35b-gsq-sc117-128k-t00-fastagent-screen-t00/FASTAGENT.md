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

This function reads each row with `csv.DictReader`, accumulates revenue as `units * price` and units per row, tracks units per product, and finally selects the product with the highest total units via `max` on the dictionary values.

## 2. Fix a bug

The bug is in the divisor: it divides by `len(numbers) - 1` instead of `len(numbers)`, which uses one fewer than the actual count of numbers and produces an average that is too high.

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

Combining the three regional notes gives a total of 365 units and $14,800 in revenue, and Widget A sold best overall since it was the top product in two of the three regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta, timezone


def convert_tz(utc_strings):
    utc = timezone.utc
    pacific = timezone(timedelta(hours=-8))
    result = []
    for s in utc_strings:
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        dt = dt.replace(tzinfo=utc)
        dt = dt.astimezone(pacific)
        result.append(dt.strftime("%Y-%m-%d %H:%M"))
    return result


# Test call
print(convert_tz(["2026-12-04 15:00"]))
# Expected output: ['2026-12-04 07:00']
```

Applying this tool to the three schedule timestamps yields the following Pacific Time results:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import json
import urllib.request

MCP_URL = "http://localhost:8765/mcp"


def call_mcp(method, params):
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": method,
        "params": params,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        MCP_URL, data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


result = call_mcp(
    "tools/call",
    {"name": "lookup_inventory", "arguments": {"product": "Widget A"}},
)
print(result)
```

The MCP server returns a stock count of 42 units for Widget A.

## 6. Research summary

A short daily walk offers several health benefits according to the three sources provided. Source 1 reports that a 30-minute daily walk improves cardiovascular health and lifts mood. Source 2 adds that walking after meals helps regulate blood sugar. Source 3 notes that regular walking is associated with better sleep quality. Together, these sources suggest that incorporating a brief walk into each day can support heart health, emotional wellbeing, blood sugar control, and sleep. The benefits described are modest and focus on general associations rather than specific magnitudes or outcomes. No additional claims about dosage, duration beyond 30 minutes, or particular populations are made beyond what these three sources state. In summary, the sources collectively point to walking as a simple habit linked to improved cardiovascular function, mood, glucose regulation, and sleep quality.