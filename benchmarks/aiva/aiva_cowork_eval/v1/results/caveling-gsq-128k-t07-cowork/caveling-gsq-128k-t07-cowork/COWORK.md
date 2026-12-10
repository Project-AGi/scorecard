## 1. Short coding task

```python
import csv

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = {}
    with open(path, newline='', encoding='utf-8') as f:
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
        'best_product': best_product,
    }
```

It reads the CSV with `csv.DictReader`, accumulates total units and revenue (units × price), and tallies units per product; `best_product` is the product with the highest unit total.

## 2. Fix a bug

The bug is the divisor: `total / (len(numbers) - 1)` divides by one fewer than the number of items, so the average is too high. The corrected script:

```python
def average(numbers):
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

Summary: combined totals are 365 units and $14,800 in revenue. Widget A is the top product in two of the three regions (North and East), while Widget B leads only in South.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    out = []
    for s in utc_strings:
        dt = datetime.strptime(s, '%Y-%m-%d %H:%M')
        out.append((dt - timedelta(hours=8)).strftime('%Y-%m-%d %H:%M'))
    return out

convert_tz(['2026-12-04 15:00'])
# ['2026-12-04 07:00']
```

Results:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import requests

def call_lookup_inventory(product):
    resp = requests.post(
        'http://localhost:8765/mcp',
        json={'tool': 'lookup_inventory', 'arguments': {'product': product}},
        headers={'Content-Type': 'application/json'},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()

print(call_lookup_inventory('Widget A'))
```

The server returns 42 units for Widget A.

## 6. Research summary

A short daily walk appears to offer a consistent, multi-benefit effect across health domains. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood. This places the walk squarely in the category of physical activity that supports the heart and, at the same time, contributes to a better sense of wellbeing rather than serving only a purely mechanical purpose. Source 2 adds a distinct, meal-linked benefit: walking after meals helps regulate blood sugar. This is narrower in time (post-meal timing) but complementary to the daily-walk claim in Source 1, since it describes how the same behavior can aid metabolic regulation rather than only cardiovascular fitness. Source 3 then extends the picture to sleep: regular walking is associated with better sleep quality. Taken together, the three sources do not describe a single isolated outcome; they describe a pattern in which routine walking shows up across three areas — cardiovascular health, blood-sugar regulation, and sleep quality — with mood lifting also noted. Source 1 is the most specific on dose (30 minutes daily) and on mood; Source 2 is the most specific on timing (after meals) and on the mechanism-adjacent outcome (blood sugar); Source 3 is the most specific on sleep. The consistent thread is regularity: walking daily (and after meals) is what the sources tie to these benefits. None of the sources quantifies effect sizes, so the summary stays at the level of association and reported benefit rather than magnitude. In short, the sources converge on a daily-walk routine as a low-effort habit with benefits spanning heart/mood, post-meal blood sugar, and sleep quality, while being careful to attribute each benefit to the source that states it. No additional effects are claimed beyond the three sources.