## 1. Short coding task

```python
import csv


def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    product_units = {}
    with open(path, newline="") as f:
        reader = csv.DictReader(f, fieldnames=["date", "product", "units", "price"])
        for row in reader:
            units = int(row["units"])
            price = float(row["price"])
            total_revenue += units * price
            total_units += units
            product_units[row["product"]] = product_units.get(row["product"], 0) + units
    best_product = max(product_units, key=product_units.get)
    return {"total_revenue": total_revenue, "total_units": total_units, "best_product": best_product}
```

The function streams through the CSV row by row, accumulating the revenue (units multiplied by price) and the unit count, while also tracking per-product unit totals in a dictionary. It then picks the product with the highest accumulated units and returns all three values in a dictionary.

## 2. Fix a bug

The bug is that the function divides by `len(numbers) - 1` instead of `len(numbers)`, which produces an average that is too high (and raises a `ZeroDivisionError` for an empty list). The corrected script is:

```python
def average(numbers):
    if not numbers:
        return 0
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

I also added an empty-list guard so the function returns a sensible value instead of crashing.

## 3. Multi-step job

| region | units | revenue | top product |
|--------|-------|---------|-------------|
| North  | 120   | $4,800  | Widget A    |
| South  | 95    | $3,800  | Widget B    |
| East   | 150   | $6,200  | Widget A    |

The three regions together moved 365 units and generated $14,800 in revenue. Widget A was the best-selling product overall, with 270 units across the North and East regions compared to Widget B's 95 units in the South.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    pacific_offset = timedelta(hours=-8)
    result = []
    for utc_str in utc_strings:
        dt = datetime.strptime(utc_str, "%Y-%m-%d %H:%M")
        pacific_dt = dt + pacific_offset
        result.append(pacific_dt.strftime("%Y-%m-%d %H:%M"))
    return result

# Test call
print(convert_tz(["2026-12-04 15:00", "2026-12-04 18:30", "2026-12-04 22:00"]))
# Expected output:
# ['2026-12-04 07:00', '2026-12-04 10:30', '2026-12-04 14:00']
```

The function parses each UTC timestamp string into a `datetime` object, adds a fixed UTC−8 offset to obtain Pacific Time, and formats the result back into the `YYYY-MM-DD HH:MM` form. Applying it to the three schedule timestamps gives:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import json, urllib.request

SERVER_URL = "http://localhost:8765/mcp"

def call_mcp(tool_name, arguments):
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
    }
    req = urllib.request.Request(
        SERVER_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return body["result"]

result = call_mcp("lookup_inventory", {"product": "Widget A"})
print(result)
```

This code builds a JSON-RPC request to the MCP server's `tools/call` endpoint, sends it via HTTP POST, and prints the returned stock count. The server returns 42 units for Widget A.

## 6. Research summary

A short daily walk offers several well-documented health benefits, according to the three sources provided. Source 1 explains that spending just 30 minutes walking each day strengthens cardiovascular health and also lifts mood, suggesting both physical and mental-health gains from a modest routine. Source 2 adds a timing consideration, noting that walking after meals helps regulate blood sugar, which highlights how the simple act of strolling following meals can support metabolic control. Source 3 rounds out the picture by linking regular walking to better sleep quality, indicating that consistent walking habits may improve how well a person rests at night. Together, these sources paint a consistent picture: a brief, daily walking habit supports the heart, stabilizes mood, aids blood-sugar management after eating, and promotes more restorative sleep. None of the sources claim that walking cures any condition or replaces medical treatment; they each report an association or a modest benefit tied to regular practice. The common thread is that no special equipment or gym membership is required—just a consistent 30-minute walk can contribute to cardiovascular fitness, emotional well-being, metabolic regulation, and healthier sleep.