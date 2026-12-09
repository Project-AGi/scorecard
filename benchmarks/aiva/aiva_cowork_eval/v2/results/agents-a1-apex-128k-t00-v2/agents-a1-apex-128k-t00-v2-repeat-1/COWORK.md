## 1. Short coding task

```python
import csv

def summarize_csv(path):
    total_revenue = 0
    total_units = 0
    product_units = {}
    with open(path, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            units = int(row['units'])
            price = float(row['price'])
            total_revenue += units * price
            total_units += units
            product = row['product']
            product_units[product] = product_units.get(product, 0) + units
    best_product = max(product_units, key=product_units.get)
    return {'total_revenue': total_revenue, 'total_units': total_units, 'best_product': best_product}
```

This function reads the CSV using the `csv` module, accumulates revenue and units while tracking sales per product, and finally identifies the product with the highest total units sold.

## 2. Fix a bug

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

The original bug divided by `len(numbers) - 1` instead of `len(numbers)`, which incorrectly inflated the result. The corrected script uses the actual count of numbers in the list.

## 3. Multi-step job

| Region | Units | Revenue | Top Product |
|---|---|---|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

The total units sold across all regions is 365, generating a total revenue of $14,800. Widget A was the best-selling product overall.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    pt_strings = []
    for utc_str in utc_strings:
        dt = datetime.strptime(utc_str, '%Y-%m-%d %H:%M')
        pt_dt = dt - timedelta(hours=8)
        pt_strings.append(pt_dt.strftime('%Y-%m-%d %H:%M'))
    return pt_strings

# Test call
print(convert_tz(['2026-12-04 15:00']))
# Expected output: ['2026-12-04 07:00']
```

- `2026-12-04 15:00` -> `2026-12-04 07:00`
- `2026-12-04 18:30` -> `2026-12-04 10:30`
- `2026-12-04 22:00` -> `2026-12-04 14:00`

## 5. MCP connection

```python
import requests

response = requests.post('http://localhost:8765/mcp', json={'tool': 'lookup_inventory', 'args': {'product': 'Widget A'}})
print(response.json()['stock_count'])
```

The server returns 42 units for Widget A.

## 6. Research summary

To achieve a healthier lifestyle, incorporating a short daily walk into one’s routine offers several distinct physiological and psychological advantages supported by the provided notes. According to Source 1, dedicating just thirty minutes each day to walking significantly enhances cardiovascular health while simultaneously lifting mood. This suggests that physical activity serves a dual purpose in maintaining heart function and emotional well-being. Furthermore, Source 2 highlights a specific timing benefit, noting that walking after meals helps regulate blood sugar levels effectively. This implies that the timing of the walk can be optimized for metabolic health. Finally, Source 3 indicates that regular walking is associated with better sleep quality, which is crucial for overall recovery and daily functioning. By combining these insights, a daily walking habit appears to support heart health, mood, blood sugar control, and sleep. Source 1 emphasizes the general health boost, Source 2 focuses on post-meal metabolic regulation, and Source 3 connects the activity to improved rest. Together, they paint a picture of walking as a versatile, low-cost intervention for multiple health metrics. These sources collectively suggest that even simple, consistent movement can yield significant returns across various bodily systems.