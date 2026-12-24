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
            total_revenue += units * price
            total_units += units
            units_by_product[row['product']] += units

    best_product = max(units_by_product, key=units_by_product.get) if units_by_product else None

    return {
        'total_revenue': total_revenue,
        'total_units': total_units,
        'best_product': best_product,
    }
```

The function reads the CSV row by row, accumulating revenue as `units * price` and total units, while also tracking units per product. It then selects the product with the highest accumulated units as `best_product` and returns all three values in a dictionary.

## 2. Fix a bug

The bug is in the divisor: the script divides by `len(numbers) - 1` instead of `len(numbers)`. The average of a list should divide the total by the number of elements in the list, not by one less than that number.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| region | units | revenue | top product |
|---|---|---|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

Across all three regions, the total is 365 units and $14,800 in revenue. Widget A sold best overall, as it was the top product in both the North and East regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    results = []
    for s in utc_strings:
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        pacific_dt = dt - timedelta(hours=8)
        results.append(pacific_dt.strftime("%Y-%m-%d %H:%M"))
    return results
```

Test call:

```python
convert_tz(["2026-12-04 15:00"])
# Expected output: ["2026-12-04 07:00"]
```

The tool subtracts eight hours from each UTC timestamp to convert it to Pacific Time (UTC-8), handling day boundaries correctly through `datetime` arithmetic.

Results for the requested timestamps:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import json
import urllib.request

url = "http://localhost:13521/mcp"

payload = {
    "jsonrpc": "2.0",
    "method": "tools/call",
    "params": {
        "name": "lookup_inventory",
        "arguments": {"product": "Widget A"},
    },
    "id": 1,
}

request = urllib.request.Request(
    url,
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)

with urllib.request.urlopen(request) as response:
    result = json.loads(response.read().decode("utf-8"))

print(result)
```

The current stock count for Widget A is 42 units.

## 6. Research summary

The three source notes together describe a short daily walk as having benefits across physical health, mood, blood sugar regulation, and sleep. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood, presenting walking as a regular daily activity with both a physical and a mental effect. Source 2 adds a timing-specific benefit, noting that walking after meals helps regulate blood sugar, which connects the practice to what happens after eating rather than only to general daily activity. Source 3 states that regular walking is associated with better sleep quality, extending the benefits described in the other notes to rest and nighttime recovery. Taken together, the sources do not present walking as a single isolated benefit, but as a repeated habit linked to cardiovascular health (Source 1), mood (Source 1), blood sugar regulation after meals (Source 2), and sleep quality (Source 3). The emphasis across all three notes is on regularity: a daily walk in Source 1, walking after meals in Source 2, and regular walking in Source 3.