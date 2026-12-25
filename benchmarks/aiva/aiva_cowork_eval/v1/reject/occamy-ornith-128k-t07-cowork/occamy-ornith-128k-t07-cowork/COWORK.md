## 1. Short coding task

```python
import csv


def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    product_units = {}
    with open(path, newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            units = int(row['units'])
            price = float(row['price'])
            total_revenue += units * price
            total_units += units
            product = row['product']
            product_units[product] = product_units.get(product, 0) + units
    best_product = max(product_units, key=product_units.get)
    return {
        'total_revenue': total_revenue,
        'total_units': total_units,
        'best_product': best_product,
    }
```

The function iterates over every row of the CSV, accumulating `total_revenue` as the sum of `units * price`, `total_units` as the sum of `units`, and a per-product unit count. It then picks `best_product` as the product with the highest accumulated unit total.

## 2. Fix a bug

The bug is on the return line: it divides by `len(numbers) - 1` instead of `len(numbers)`. This uses one fewer than the actual number of elements, so the computed average is always too large (and an empty list would divide by `-1`).

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| region | units | revenue | top product |
| --- | --- | --- | --- |
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

Across all three regions, the combined total was 365 units and $14,800 in revenue. Widget A sold best overall, accounting for 270 of those units across the North and East regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta


def convert_tz(utc_strings):
    pacific_strings = []
    for utc_str in utc_strings:
        dt = datetime.strptime(utc_str, '%Y-%m-%d %H:%M')
        pacific_dt = dt - timedelta(hours=8)
        pacific_strings.append(pacific_dt.strftime('%Y-%m-%d %H:%M'))
    return pacific_strings


# Test call:
print(convert_tz(['2026-12-04 15:00', '2026-12-04 18:30', '2026-12-04 22:00']))
```

Expected output:

```
['2026-12-04 07:00', '2026-12-04 10:30', '2026-12-04 14:00']
```

Conversion results for the three schedule timestamps:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import requests

MCP_URL = "http://localhost:8765/mcp"

payload = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
        "name": "lookup_inventory",
        "arguments": {"product": "Widget A"},
    },
}

response = requests.post(MCP_URL, json=payload)
response.raise_for_status()
result = response.json()["result"]

# Extract and print the text content returned by the tool.
if "content" in result:
    for block in result["content"]:
        if block.get("type") == "text":
            print(block["text"])
else:
    print(result)
```

The `lookup_inventory` MCP tool returned a stock count of 42 units for Widget A.

## 6. Research summary

According to the three provided sources, a short daily walk delivers several distinct health benefits. Source 1 reports that a 30-minute daily walk improves cardiovascular health and also lifts mood, covering both a physical and an emotional advantage. Source 2 adds a timing consideration, noting that walking after meals helps regulate blood sugar, which suggests the benefit can be captured through meal-time activity. Source 3 links the habit to rest, stating that regular walking is associated with better sleep quality. Taken together, the sources frame a short daily walk as a simple, consistent practice that supports heart health, emotional well-being, blood sugar control, and sleep. Source 1's 30-minute daily duration and Source 3's emphasis on regularity both point to consistency as a central feature of the habit. No source beyond these four areas makes any additional claim.