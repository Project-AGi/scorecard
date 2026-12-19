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

The function reads the CSV with `csv.DictReader`, accumulating revenue as units multiplied by price and tracking units per product. It then returns the total revenue, total units, and the product with the highest total units.

## 2. Fix a bug

The bug is dividing by `len(numbers) - 1` instead of `len(numbers)`. An average should be the total divided by the number of items in the list, so subtracting one gives an incorrect result.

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

In total, the three regions sold 365 units for $14,800 in revenue. Widget A sold best overall, as it was the top product in both the North and East regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta


def convert_tz(utc_strings):
    pacific_strings = []
    for s in utc_strings:
        utc_dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        pacific_dt = utc_dt - timedelta(hours=8)
        pacific_strings.append(pacific_dt.strftime("%Y-%m-%d %H:%M"))
    return pacific_strings
```

Test call:

```python
convert_tz(["2026-12-04 15:00"])
# Expected output: ["2026-12-04 07:00"]
```

Converted timestamps (Pacific Time, UTC-8):

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import requests

server_url = "http://localhost:13521/mcp"

# Initialize the MCP session
init_response = requests.post(
    server_url,
    json={
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "cowork-agent", "version": "1.0"},
        },
    },
)
init_response.raise_for_status()

# Call the lookup_inventory tool for Widget A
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
)
call_response.raise_for_status()

result = call_response.json()
print(result)
```

The stock count for Widget A is 42 units.

## 6. Research summary

The three source notes together present a short daily walk as a simple routine with benefits across physical health, daily wellbeing, and sleep. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood, suggesting that a modest amount of regular walking can be associated with both heart-related health and a positive effect on mood. Source 2 adds a specific timing-related benefit, noting that walking after meals helps regulate blood sugar, which connects the practice to managing blood sugar levels following eating. Source 3 extends the picture beyond the day itself, stating that regular walking is associated with better sleep quality, indicating a possible link between regular walking habits and how well a person sleeps. Taken together, the sources describe benefits in three areas: cardiovascular health and mood (Source 1), blood sugar regulation after meals (Source 2), and sleep quality (Source 3). The notes do not claim more than this; they present a 30-minute daily walk (Source 1), post-meal walking (Source 2), and regular walking (Source 3) as practices linked to these outcomes, without specifying additional mechanisms, populations, or effects beyond those stated.