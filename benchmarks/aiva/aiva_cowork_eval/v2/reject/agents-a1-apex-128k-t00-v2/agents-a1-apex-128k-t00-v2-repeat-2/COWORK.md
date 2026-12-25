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

This function reads the CSV using the `csv` module, accumulates revenue and units, and tracks product sales to identify the top seller. It returns a dictionary containing the aggregated metrics.

## 2. Fix a bug

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

The original bug divided by `len(numbers) - 1`, which incorrectly reduced the denominator and skewed the result. The corrected script uses `len(numbers)` to properly calculate the mean.

## 3. Multi-step job

| Region | Units | Revenue | Top Product |
|---|---|---|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

Total units sold across all regions were 365, generating a total revenue of $14,800. Widget A was the best-selling product overall.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    result = []
    for ts in utc_strings:
        dt = datetime.strptime(ts, '%Y-%m-%d %H:%M')
        pt = dt - timedelta(hours=8)
        result.append(pt.strftime('%Y-%m-%d %H:%M'))
    return result

# Test call
print(convert_tz(['2026-12-04 15:00']))
# Expected output: ['2026-12-04 07:00']
```

Results:
- `2026-12-04 07:00`
- `2026-12-04 10:30`
- `2026-12-04 14:00`

## 5. MCP connection

```python
import requests

def get_stock():
    response = requests.post(
        'http://localhost:8765/mcp',
        json={'tool': 'lookup_inventory', 'arguments': {'product': 'Widget A'}}
    )
    print(response.json()['result'])

get_stock()
```

The stock count for Widget A is 42 units.

## 6. Research summary

A short daily walk offers several distinct health benefits supported by the provided sources. According to Source 1, dedicating just thirty minutes each day to walking can significantly improve cardiovascular health while simultaneously lifting mood. This suggests that physical activity serves both physiological and psychological functions effectively. Furthermore, Source 2 highlights a specific timing benefit, noting that walking after meals helps regulate blood sugar levels. This implies that integrating walking into daily routines around meal times can aid metabolic health significantly. Finally, Source 3 indicates that regular walking is associated with better sleep quality, suggesting a positive impact on rest and recovery cycles. Combining these findings, a consistent walking habit appears to support heart health, emotional well-being, metabolic regulation, and sleep patterns. Each source contributes a specific angle to the overall picture of walking as a beneficial daily practice for general wellness. In summary, the evidence points to walking as a simple yet effective strategy for enhancing multiple aspects of physical and mental health.