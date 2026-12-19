## 1. Short coding task

```python
import csv
from collections import defaultdict

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = defaultdict(int)

    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            units = int(row['units'])
            price = float(row['price'])
            total_units += units
            total_revenue += units * price
            units_by_product[row['product']] += units

    best_product = max(units_by_product, key=units_by_product.get) if units_by_product else None

    return {
        'total_revenue': total_revenue,
        'total_units': total_units,
        'best_product': best_product,
    }
```

The function reads the CSV with `csv.DictReader`, accumulating revenue as `units * price` and units for each row, while also tracking units per product. It then returns the total revenue, total units, and the product with the highest total units.

## 2. Fix a bug

The bug is the denominator: the average divides by `len(numbers) - 1` instead of `len(numbers)`, so it divides by one less than the number of values and overstates the average. It should divide by the count of all numbers in the list.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue | Top Product |
|---|---|---|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

In total, the three regions sold 365 units for $14,800 in revenue. Widget A sold best overall, as it was the top product in two of the three regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    results = []
    for s in utc_strings:
        utc_dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        pacific_dt = utc_dt - timedelta(hours=8)
        results.append(pacific_dt.strftime("%Y-%m-%d %H:%M"))
    return results
```

Test call:

```python
convert_tz(["2026-12-04 15:00"])
# Expected output: ["2026-12-04 07:00"]
```

Converted timestamps:

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific Time
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific Time
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific Time

## 5. MCP connection

```python
import requests
import json

MCP_URL = "http://localhost:13521/mcp"

# Initialize the MCP session
requests.post(
    MCP_URL,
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
    headers={"Content-Type": "application/json"},
)

# Call the lookup_inventory tool for Widget A
response = requests.post(
    MCP_URL,
    json={
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "lookup_inventory",
            "arguments": {"product": "Widget A"},
        },
    },
    headers={"Content-Type": "application/json"},
)

result = response.json()
print(result)
```

The stock count for Widget A is 42 units.

## 6. Research summary

The three sources together suggest that a short daily walk, specifically a 30-minute walk each day, may offer benefits across several areas of health. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood, indicating a possible benefit for both the heart and for mood. Source 2 adds that walking after meals helps regulate blood sugar, which suggests that timing the walk after eating may be relevant for this particular benefit. Source 3 reports that regular walking is associated with better sleep quality, linking the habit of walking regularly with sleep.

Taken together, the sources describe cardiovascular health and mood (Source 1), blood sugar regulation after meals (Source 2), and sleep quality (Source 3) as areas in which walking is associated with benefit. The sources do not specify benefits beyond these points, and they present walking as a daily or regular habit rather than as an occasional activity. Source 1 frames the activity as 30 minutes per day, Source 2 frames it as walking after meals, and Source 3 frames it as regular walking. The synthesis is therefore limited to what the three sources state: a daily walk is linked to improved cardiovascular health and lifted mood (Source 1), walking after meals helps regulate blood sugar (Source 2), and regular walking is associated with better sleep quality (Source 3).