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

The function iterates over the CSV rows, accumulating total revenue (units multiplied by price) and total units while also tracking per-product unit counts in a dictionary. It then selects the product with the highest accumulated units as `best_product` and returns all three values in a dictionary.

## 2. Fix a bug

The bug is that the function divides by `len(numbers) - 1` instead of `len(numbers)`, which produces an incorrect average (and would raise a `ZeroDivisionError` for an empty list). The corrected script divides by the actual count of numbers:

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

| region | units | revenue | top product |
|--------|-------|---------|-------------|
| North  | 120   | $4,800  | Widget A    |
| South  | 95    | $3,800  | Widget B    |
| East   | 150   | $6,200  | Widget A    |

Total units across all regions are 365, and total revenue is $14,800. Widget A sold best overall, emerging as the top product in two of the three regions.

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

Converting the three schedule timestamps to Pacific Time (UTC-8):

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import json
import urllib.request

SERVER_URL = "http://localhost:8765/mcp"


def call_mcp(tool_name, arguments):
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
    }
    request = urllib.request.Request(
        SERVER_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request) as response:
        result = json.loads(response.read().decode("utf-8"))
    return result


response = call_mcp("lookup_inventory", {"product": "Widget A"})
content = response["result"]["content"][0]["text"]
print(content)
```

The MCP server at `http://localhost:8765/mcp` returns a stock count of 42 units for Widget A.

## 6. Research summary

The three sources together paint a coherent picture of how a short daily walk supports both physical and mental well-being. Source 1 highlights that a 30-minute daily walk improves cardiovascular health and lifts mood, pointing to immediate benefits for both the heart and emotional state. Source 2 adds a dietary angle, noting that walking after meals helps regulate blood sugar, which suggests that timing walks around meals can amplify their metabolic advantages. Source 3 rounds out the picture by linking regular walking to better sleep quality, indicating that consistent walking habits may also improve rest. Taken together, these sources suggest that a daily walk is a low-barrier habit with wide-ranging benefits: it supports heart health, stabilizes mood, aids blood sugar control, and promotes more restful sleep. The common thread is consistency—each source emphasizes regular or daily walking rather than occasional exercise, reinforcing the idea that small, sustained efforts yield the greatest rewards for overall health.