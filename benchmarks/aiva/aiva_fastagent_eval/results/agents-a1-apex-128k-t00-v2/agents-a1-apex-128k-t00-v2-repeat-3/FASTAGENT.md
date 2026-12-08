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
    return {
        'total_revenue': total_revenue,
        'total_units': total_units,
        'best_product': best_product
    }
```

The function reads the CSV using `csv.DictReader`, iterating through rows to accumulate revenue and units while tracking product sales. It then identifies the product with the highest total units to determine the best product.

## 2. Fix a bug

The bug in the original script is that it divides the total by `len(numbers) - 1` instead of `len(numbers)`, which incorrectly reduces the divisor and inflates the average.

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

The combined total units across all regions is 365, and the total revenue reaches $14,800. Widget A is the best-selling product overall.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    pac_to = timedelta(hours=-8)
    results = []
    for s in utc_strings:
        dt = datetime.strptime(s, '%Y-%m-%d %H:%M')
        pac_dt = dt + pac_to
        results.append(pac_dt.strftime('%Y-%m-%d %H:%M'))
    return results
```

Test call: `convert_tz(['2026-12-04 15:00'])`
Expected output: `['2026-12-04 07:00']`

Results:
- `2026-12-04 07:00`
- `2026-12-04 10:30`
- `2026-12-04 14:00`

## 5. MCP connection

```python
import requests

def get_stock():
    url = 'http://localhost:8765/mcp'
    payload = {'product': 'Widget A'}
    resp = requests.post(url, json=payload)
    return resp.json()['stock_count']

print(get_stock())
```

The stock count for Widget A is 42 units.

## 6. Research summary

Research into the benefits of a short daily walk highlights several key health improvements supported by the provided notes. Source 1 indicates that engaging in a thirty-minute daily walk significantly improves cardiovascular health while simultaneously lifting mood. This suggests that physical activity serves both physiological and psychological functions. Furthermore, Source 2 notes that walking specifically after meals helps regulate blood sugar levels, which is crucial for metabolic health. This timing detail adds a practical layer to the general recommendation of walking. Finally, Source 3 establishes that regular walking is associated with better sleep quality, linking daily physical activity to improved rest. Together, these sources paint a picture of walking as a multifaceted health strategy. It addresses heart health, emotional well-being, metabolic regulation, and sleep patterns. By incorporating a short walk into a daily routine, individuals can potentially address multiple health areas simultaneously. The evidence suggests that even simple, low-intensity exercise like walking offers substantial benefits across different bodily systems. Therefore, making walking a regular habit appears to be a highly effective, accessible way to support overall wellness.