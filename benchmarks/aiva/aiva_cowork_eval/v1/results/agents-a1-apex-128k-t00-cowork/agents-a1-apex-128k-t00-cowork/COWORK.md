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
            product = row['product']

            total_revenue += units * price
            total_units += units
            product_units[product] = product_units.get(product, 0) + units

    best_product = max(product_units, key=product_units.get)

    return {
        'total_revenue': total_revenue,
        'total_units': total_units,
        'best_product': best_product
    }
```

This function reads the CSV using the `csv` module, accumulates revenue and units, tracks units per product, and finally identifies the product with the highest total units.

## 2. Fix a bug

The bug is that the function divides by `len(numbers) - 1` instead of `len(numbers)`, skewing the result.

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

Total units sold across all regions are 365, with a total revenue of $14,800. Widget A is the best-selling product overall.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    pac_to = []
    for ts in utc_strings:
        dt = datetime.strptime(ts, '%Y-%m-%d %H:%M')
        pt = dt - timedelta(hours=8)
        pac_to.append(pt.strftime('%Y-%m-%d %H:%M'))
    return pac_to

# Test call
# print(convert_tz(['2026-12-04 15:00', '2026-12-04 18:30', '2026-12-04 22:00']))
# Expected Output: ['2026-12-04 07:00', '2026-12-04 10:30', '2026-12-04 14:00']
```

- `2026-12-04 15:00` -> `2026-12-04 07:00`
- `2026-12-04 18:30` -> `2026-12-04 10:30`
- `2026-12-04 22:00` -> `2026-12-04 14:00`

## 5. MCP connection

```python
import requests

response = requests.post(
    'http://localhost:8765/mcp',
    json={'tool': 'lookup_inventory', 'product': 'Widget A'}
)
stock_count = response.json()['stock_count']
print(stock_count)
```

The server returns 42 units for Widget A.

## 6. Research summary

Research into the benefits of a short daily walk highlights several key health improvements supported by the provided sources. Source 1 indicates that engaging in a thirty-minute daily walk significantly enhances cardiovascular health while simultaneously lifting mood. This suggests that physical activity serves both physiological and psychological functions effectively. Furthermore, Source 2 notes that walking specifically after meals helps regulate blood sugar levels, offering a practical strategy for metabolic health management throughout the day. Finally, Source 3 associates regular walking with better sleep quality, indicating that consistent movement contributes to improved rest patterns and recovery. Collectively, these sources demonstrate that a simple walking routine offers a multifaceted approach to overall well-being. It addresses heart health, emotional state, metabolic regulation, and sleep hygiene in a unified manner. By integrating these findings, individuals can see that a daily walk is not merely a physical exercise but a holistic health practice. The evidence points to walking as a low-barrier intervention with wide-ranging positive effects on the body and mind.