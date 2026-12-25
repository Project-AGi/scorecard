## 1. Short coding task

```python
import csv

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = {}
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            units = float(row['units'])
            price = float(row['price'])
            total_units += units
            total_revenue += units * price
            units_by_product[row['product']] = units_by_product.get(row['product'], 0.0) + units
    best_product = max(units_by_product, key=units_by_product.get) if units_by_product else None
    return {'total_revenue': total_revenue, 'total_units': total_units, 'best_product': best_product}
```

It reads each row, accumulates units and revenue (units × price), and keeps a per-product running total of units; the product with the highest total units is returned as `best_product`.

## 2. Fix a bug

The bug is the denominator: it divides by `len(numbers) - 1` instead of `len(numbers)`, so the average is inflated (and raises a division error on a single-element list).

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

Total units: 365 (120 + 95 + 150). Total revenue: $14,800 ($4,800 + $3,800 + $6,200). Widget A is the top product in two of the three regions (North and East), so it leads overall by region-level evidence; a precise product-level total across all regions is not given. East is the largest region by both units and revenue.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    return [(datetime.strptime(s, '%Y-%m-%d %H:%M') - timedelta(hours=8)).strftime('%Y-%m-%d %H:%M') for s in utc_strings]
```

Test call:

```python
convert_tz(['2026-12-04 15:00'])  # expected: ['2026-12-04 07:00']
```

Results (UTC-8):

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import json
import urllib.request

def call_mcp_lookup_inventory(product):
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "lookup_inventory", "arguments": {"product": product}}
    }
    req = urllib.request.Request(
        "http://localhost:8765/mcp",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())

print(call_mcp_lookup_inventory("Widget A"))
```

The server returns 42 units for Widget A.

## 6. Research summary

Across the three sources, a short daily walk is consistently tied to multiple benefits. Source 1 reports that a 30-minute daily walk improves cardiovascular health and lifts mood. Source 2 adds that walking after meals helps regulate blood sugar. Source 3 notes that regular walking is associated with better sleep quality. Taken together, the sources describe walking as a single habit that touches physical fitness, mental wellbeing, post-meal metabolism, and rest. Source 1 is the anchor: a daily, time-bounded bout (30 minutes) is what drives cardiovascular improvement and mood lift, which frames walking as a routine rather than an occasional event. Source 2 specifies a timing refinement — walking after meals — and ties that to blood sugar regulation, so the benefit is not only "any walk" but a walk placed around eating. Source 3 extends the pattern into nighttime recovery, linking regular walking with better sleep quality, which complements the mood benefit: better sleep is consistent with improved wellbeing. The three sources are complementary rather than redundant: one covers daytime physical/mental health, one covers post-meal blood sugar, and one covers sleep. A reader should not over-claim beyond them: the sources do not give effect sizes, exact durations beyond Source 1's 30 minutes, or quantitative ranges, and they do not state that walking alone cures any condition. What they do collectively support is that regular, daily walking — including a post-meal walk — is associated with cardiovascular health, mood lift, blood sugar regulation, and better sleep quality. That is the core synthesis: a small daily habit with broad, multi-system benefits across body, mood, metabolism, and rest.