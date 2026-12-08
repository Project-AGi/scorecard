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

This function streams through the CSV row by row, accumulating revenue and units while also tracking per-product unit totals in a dictionary. It then selects the product with the highest cumulative units as `best_product` and returns all three metrics in a dictionary.

## 2. Fix a bug

The bug is that the function divides by `len(numbers) - 1` instead of `len(numbers)`, which produces an incorrectly high average (and raises a `ZeroDivisionError` for a single-element list). The corrected script divides by the actual count of numbers:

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

| Region | Units | Revenue | Top Product |
|--------|-------|---------|-------------|
| North  | 120   | $4,800  | Widget A    |
| South  | 95    | $3,800  | Widget B    |
| East   | 150   | $6,200  | Widget A    |

Total units across all regions are 365, and total revenue is $14,800. Widget A sold best overall, leading in two of the three regions (North and East).

## 4. Build a tool

```python
from datetime import datetime, timedelta


def convert_tz(utc_strings):
    result = []
    for utc_str in utc_strings:
        utc_dt = datetime.strptime(utc_str, "%Y-%m-%d %H:%M")
        pacific_dt = utc_dt - timedelta(hours=8)
        result.append(pacific_dt.strftime("%Y-%m-%d %H:%M"))
    return result


# Test call
print(convert_tz(["2026-12-04 15:00", "2026-12-04 18:30", "2026-12-04 22:00"]))
# Expected output:
# ['2026-12-04 07:00', '2026-12-04 10:30', '2026-12-04 14:00']
```

Conversion results for the three schedule timestamps:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import httpx

MCP_URL = "http://localhost:8765/mcp"

with httpx.Client() as client:
    # Initialize the MCP session
    init_resp = client.post(
        MCP_URL,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "fastagent", "version": "1.0"},
            },
        },
    )
    # Call the lookup_inventory tool
    call_resp = client.post(
        MCP_URL,
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "lookup_inventory",
                "arguments": {"product": "Widget A"},
            },
        },
    )
    result = call_resp.json()["result"]["content"][0]["text"]
    print(result)
```

The MCP server at `http://localhost:8765/mcp` returns a stock count of 42 units for Widget A.

## 6. Research summary

A short daily walk offers several health benefits supported by the three sources. Source 1 reports that a 30-minute daily walk improves cardiovascular health and lifts mood, highlighting both physical and mental well-being gains. Source 2 adds that walking after meals helps regulate blood sugar, pointing to a specific timing strategy that can support metabolic health. Source 3 notes that regular walking is associated with better sleep quality, extending the benefits of this simple activity to rest and recovery. Together, the three sources paint a consistent picture: incorporating a daily walk—whether for 30 minutes, after meals, or as a regular habit—can improve heart health, stabilize mood, aid blood sugar control, and enhance sleep. No additional claims beyond these four points are made here.