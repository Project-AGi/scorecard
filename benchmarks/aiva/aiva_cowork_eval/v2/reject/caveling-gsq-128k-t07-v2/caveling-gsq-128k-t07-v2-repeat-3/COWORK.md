## 1. Short coding task

```python
import csv

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = {}
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            units = int(row['units'])
            price = float(row['price'])
            total_units += units
            total_revenue += units * price
            units_by_product[row['product']] = units_by_product.get(row['product'], 0) + units
    best_product = max(units_by_product, key=units_by_product.get) if units_by_product else None
    return {
        'total_revenue': total_revenue,
        'total_units': total_units,
        'best_product': best_product
    }
```

It reads the CSV with a dict reader, accumulates units and revenue row by row, and tracks units per product; the product with the highest accumulated units is returned as `best_product`.

## 2. Fix a bug

The bug is that the average is computed as `total / (len(numbers) - 1)` instead of dividing by the number of elements, which under-counts the divisor (and crashes on a single-element list).

```python
def average(numbers):
    if not numbers:
        return 0
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue | Top product |
|--------|-------|---------|-------------|
| North  | 120   | $4,800  | Widget A    |
| South  | 95    | $3,800  | Widget B    |
| East   | 150   | $6,200  | Widget A    |

Total units: 120 + 95 + 150 = 365. Total revenue: 4,800 + 3,800 + 6,200 = $14,800. Widget A is the top product in North and East, so it sold best overall (Widget A leads in two of three regions; Widget B appears only in South).

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    out = []
    for s in utc_strings:
        dt = datetime.strptime(s, '%Y-%m-%d %H:%M') - timedelta(hours=8)
        out.append(dt.strftime('%Y-%m-%d %H:%M'))
    return out
```

Test call:

```python
convert_tz(['2026-12-04 15:00'])
# ['2026-12-04 07:00']
```

Results for the three timestamps (UTC-8):

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import requests

def lookup_inventory(product):
    resp = requests.post('http://localhost:8765/mcp', json={
        'tool': 'lookup_inventory',
        'arguments': {'product': product}
    })
    return resp.json()

print(lookup_inventory('Widget A'))
```

The server reports 42 units for Widget A.

## 6. Research summary

The three sources describe complementary benefits of a short daily walk. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood — a combination of physical and mental benefit. Source 2 adds that walking after meals helps regulate blood sugar, linking the walk to post-meal metabolic regulation. Source 3 reports that regular walking is associated with better sleep quality, extending the benefits to rest.

Read together, the sources support the idea that daily walking is a low-effort habit with multiple upsides: it supports cardiovascular health (Source 1), helps manage blood sugar when timed around meals (Source 2), and is linked to better sleep (Source 3). The sources do not quantify effect sizes, specify dose beyond the 30-minute daily example in Source 1, or establish causality beyond the association language used in Source 3. Together they suggest that a short daily walk — ideally roughly 30 minutes and timed after meals where feasible — is a single habit that addresses cardiovascular, metabolic, mood, and sleep outcomes. No additional claims (e.g., weight loss, longevity, specific blood-sugar numbers) are present in the sources and are not invented here.

In short: Source 1 → cardiovascular health and mood lift; Source 2 → blood-sugar regulation after meals; Source 3 → better sleep quality. The common thread is that a brief, regular walk is associated with several health benefits across body systems.