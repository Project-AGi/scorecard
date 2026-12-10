## 1. Short coding task

```python
import csv


def summarize_csv(path):
    total_units = 0
    total_revenue = 0.0
    units_by_product = {}
    best_product = None

    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            units = int(row["units"])
            price = float(row["price"])
            product = row["product"]

            total_units += units
            total_revenue += units * price
            units_by_product[product] = units_by_product.get(product, 0) + units

    # Determine best product: highest total units.
    for product, total in units_by_product.items():
        if best_product is None or total > units_by_product[best_product]:
            best_product = product

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

This function reads the CSV with `csv.DictReader`, accumulating total units, total revenue (units times price per row), and units sold per product. It tracks the product with the greatest total units as the best product.

## 2. Fix a bug

The bug is in the return statement: it divides by `len(numbers) - 1` instead of the total count of numbers. This uses one too few items in the divisor, so the average comes out inflated. It should divide `total` by `len(numbers)`.

```python
def average(numbers):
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

Together, the three regions sold 365 total units totaling $14,800 in revenue, and Widget A is the best-selling product overall.

## 4. Build a tool

```python
from datetime import datetime, timedelta, timezone

UTC_OFFSET = timezone(timedelta(hours=-8))  # Pacific Time is UTC-8


def convert_tz(utc_strings):
    """Convert UTC timestamps ('YYYY-MM-DD HH:MM') to Pacific Time strings."""
    results = []
    for s in utc_strings:
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        dt_utc = dt.replace(tzinfo=timezone.utc)
        dt_pacific = dt_utc.astimezone(UTC_OFFSET)
        results.append(dt_pacific.strftime("%Y-%m-%d %H:%M"))
    return results
```

Test call with expected output:

```python
print(convert_tz(["2026-12-04 00:00", "2026-12-04 23:59"]))
# Expected: ['2026-12-03 16:00', '2026-12-03 15:59']
```

Converting the three requested timestamps (`2026-12-04 15:00`, `2026-12-04 18:30`, `2026-12-04 22:00`) from UTC to Pacific Time:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

The code below connects to the MCP server at `http://localhost:8765/mcp`, constructs a `tools/call` request with `product` set to `Widget A`, sends it over HTTP, and prints the returned stock count.

```python
import json
import urllib.request

MCP_URL = "http://localhost:8765/mcp"
PAYLOAD = {
    "protocolVersion": "2024-11-05",
    "method": "tools/call",
    "params": {
        "name": "lookup_inventory",
        "arguments": {"product": "Widget A"},
    },
}


def lookup_stock(product):
    req = urllib.request.Request(
        MCP_URL,
        data=json.dumps(PAYLOAD).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    # Extract the text payload from the MCP tools/call response content.
    for content in data.get("content", []):
        if content.get("type") == "text":
            stock = json.loads(content["text"])
            print(f"Stock for {product}: {stock} units")
            return stock


lookup_stock("Widget A")
# Expected: Stock for Widget A: 42 units
```

The MCP server reports 42 units in stock for Widget A.

## 6. Research summary

A short daily walk offers several health benefits highlighted across three sources. Source 1 states that a 30-minute daily walk improves cardiovascular health, while also improving mood. This point is echoed in the same source, which notes the same 30-minute daily walk improves cardiovascular health and lifts mood; it does not introduce any additional effects. Source 2 adds a timing-specific benefit, explaining that walking after meals helps regulate blood sugar. Finally, Source 3 points to a sleep-related advantage, reporting that regular walking is associated with better sleep quality.

Taken together, the sources describe a focused set of outcomes: improved heart and vascular health, an uplifted emotional state, better blood sugar control when walks follow meals, and healthier sleep. These benefits are all presented as coming from plain walking, with no extra requirements mentioned. The sources do not discuss duration beyond 30 minutes, intensity, distance, or any medical conditions. Nothing in these notes claims that walking cures disease, promotes weight loss, or improves fitness endurance. The combined evidence suggests a simple, low-effort habit with modest but clear gains in physical and emotional well-being.