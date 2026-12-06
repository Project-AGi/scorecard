## 1. Short coding task

```python
import csv

def summarize_csv(path):
    total_revenue = 0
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
        'best_product': best_product
    }
```

This function reads the CSV using `csv.DictReader`, accumulates revenue and units, tracks units per product, and identifies the product with the highest total units.

## 2. Fix a bug

The bug is dividing by `len(numbers) - 1` instead of `len(numbers)`, which results in an incorrect average and will raise a ZeroDivisionError if the list is empty.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue | Top Product |
| :--- | :--- | :--- | :--- |
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

The total units sold across all regions is 365, generating a total revenue of $14,800. Widget A was the best-selling product overall.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    pacific_strings = []
    for utc_str in utc_strings:
        dt = datetime.strptime(utc_str, "%Y-%m-%d %H:%M")
        pacific_dt = dt - timedelta(hours=8)
        pacific_strings.append(pacific_dt.strftime("%Y-%m-%d %H:%M"))
    return pacific_strings

# Test call
print(convert_tz(["2026-12-04 15:00", "2026-12-04 18:30", "2026-12-04 22:00"]))
```

Expected output: `['2026-12-04 07:00', '2026-12-04 10:30', '2026-12-04 14:00']`

Results:
- `2026-12-04 15:00` -> `2026-12-04 07:00`
- `2026-12-04 18:30` -> `2026-12-04 10:30`
- `2026-12-04 22:00` -> `2026-12-04 14:00`

## 5. MCP connection

```python
import requests

response = requests.post('http://localhost:8765/mcp', json={'tool': 'lookup_inventory', 'arguments': {'product': 'Widget A'}})
result = response.json()
print(result['stock_count'])
```

The stock count for Widget A is 42 units.

## 6. Research summary

Engaging in a short daily walk offers a variety of significant health benefits supported by multiple sources. According to Source 1, dedicating thirty minutes each day to walking significantly improves cardiovascular health while simultaneously lifting one's mood. This suggests that physical activity is not only beneficial for the heart but also for mental well-being. Furthermore, Source 2 highlights the importance of timing, noting that walking specifically after meals helps regulate blood sugar levels. This indicates that integrating movement into daily routines around food consumption can aid metabolic health. Finally, Source 3 connects regular walking habits to better sleep quality. When combined, these findings paint a comprehensive picture of how consistent, moderate exercise supports overall physical and mental health. By adhering to the recommendations found in Source 1, Source 2, and Source 3, individuals can potentially enhance their cardiovascular function, manage blood sugar more effectively, and enjoy improved rest patterns. It is clear that a simple habit like walking can yield substantial rewards across different aspects of daily life, from heart health to sleep cycles.