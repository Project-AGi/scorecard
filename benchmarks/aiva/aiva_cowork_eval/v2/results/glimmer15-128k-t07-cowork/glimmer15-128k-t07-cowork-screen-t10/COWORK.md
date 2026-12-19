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
            total_units += units
            total_revenue += units * price
            units_by_product[row["product"]] += units

    best_product = max(units_by_product, key=units_by_product.get) if units_by_product else None

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

The function reads the CSV with `csv.DictReader`, accumulating units, units × price for revenue, and units per product. It then returns the totals and the product with the highest accumulated units.

## 2. Fix a bug

The bug is dividing by `len(numbers) - 1` instead of `len(numbers)`. An average should divide the total by the number of values, so subtracting one inflates the result.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue | Top product |
|---|---:|---:|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

Across all three regions, total sales were 365 units for $14,800 in revenue. Widget A sold best overall, as it was the top product in two of the three regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta


def convert_tz(utc_strings):
    pacific = []
    for s in utc_strings:
        utc_dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        pacific_dt = utc_dt - timedelta(hours=8)
        pacific.append(pacific_dt.strftime("%Y-%m-%d %H:%M"))
    return pacific


# Test call
print(convert_tz(["2026-12-04 15:00"]))
# Expected output: ['2026-12-04 07:00']
```

The function parses each UTC timestamp, subtracts eight hours for Pacific Time (UTC-8), and formats the result in the same form, handling dates that roll back to the previous day.

Converting the three given timestamps:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import requests

server_url = "http://localhost:13521/mcp"

# Initialize the MCP session.
init_response = requests.post(
    server_url,
    json={
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "cowork-client", "version": "1.0"},
        },
    },
    headers={
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    },
)
init_response.raise_for_status()

# Call the lookup_inventory tool.
call_response = requests.post(
    server_url,
    json={
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "lookup_inventory",
            "arguments": {"product": "Widget A"},
        },
    },
    headers={
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    },
)
call_response.raise_for_status()

print(call_response.json())
```

The stock count for Widget A is 42 units.

## 6. Research summary

The three sources together describe several benefits of a short daily walk, covering physical health, mood, blood sugar, and sleep. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood, suggesting that even a moderate daily amount of walking may benefit both the heart and how a person feels during the day. Source 2 adds that walking after meals helps regulate blood sugar, which points to timing as well as duration: a walk placed after eating is presented as helpful for blood sugar regulation. Source 3 states that regular walking is associated with better sleep quality, extending the picture beyond daytime benefits to nighttime rest. Taken together, the sources portray a short daily walk not as a single isolated benefit but as a routine linked to cardiovascular health, mood, blood sugar regulation after meals, and sleep quality (Source 1, Source 2, Source 3). The consistency of these accounts supports the idea that a simple, regular habit — a 30-minute daily walk, including after meals — is associated in these sources with multiple aspects of daily wellbeing.