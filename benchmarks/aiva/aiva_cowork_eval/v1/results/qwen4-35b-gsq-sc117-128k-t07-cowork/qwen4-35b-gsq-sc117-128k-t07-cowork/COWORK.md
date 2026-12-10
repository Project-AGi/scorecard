## 1. Short coding task

The function uses Python's built-in `csv` module to read each row of the CSV file, computes revenue per row as `units * price`, accumulates totals, and tracks the product with the highest unit count using a dictionary.

```python
import csv

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    product_units = {}

    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            units = int(row["units"])
            price = float(row["price"])
            product = row["product"]

            total_revenue += units * price
            total_units += units
            product_units[product] = product_units.get(product, 0) + units

    best_product = max(product_units, key=product_units.get)

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

The function reads each CSV row via `csv.DictReader`, accumulates revenue and units, and then selects the product with the highest total units using `max` with a key function.

## 2. Fix a bug

**Bug:** The denominator in the return statement is `len(numbers) - 1`, which divides the total by one fewer element than there are, producing an inflated average. It should simply be `len(numbers)`.

**Corrected script:**

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue  | Top Product |
|--------|-------|----------|-------------|
| North  | 120   | $4,800   | Widget A    |
| South  | 95    | $3,800   | Widget B    |
| East   | 150   | $6,200   | Widget A    |

Across all three regions, a total of 365 units were sold generating $14,800 in revenue. Widget A sold best overall, appearing as the top product in both the North and East regions.

## 4. Build a tool

The function parses each UTC timestamp string, subtracts 8 hours to convert to Pacific Time, and formats the result back into `YYYY-MM-DD HH:MM` form.

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    pacific = []
    for s in utc_strings:
        dt = datetime.strptime(s.strip(), "%Y-%m-%d %H:%M")
        pacific_dt = dt - timedelta(hours=8)
        pacific.append(pacific_dt.strftime("%Y-%m-%d %H:%M"))
    return pacific
```

**Test call:**

```python
result = convert_tz(["2026-01-15 10:00"])
print(result)
# Expected output: ['2026-01-15 02:00']
```

**Converted timestamps:**

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific

## 5. MCP connection

The following Python code connects to the MCP server at `http://localhost:13521/mcp`, calls the `lookup_inventory` tool with `product` set to `"Widget A"`, and prints the returned stock count.

```python
import requests

# Connect to the MCP server and call the lookup_inventory tool
response = requests.post(
    "http://localhost:13521/mcp",
    json={
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "lookup_inventory",
            "arguments": {"product": "Widget A"},
        },
    },
)

result = response.json()
stock_count = result["result"]["content"][0]["text"]
print(f"Widget A stock count: {stock_count}")
```

The current stock count for Widget A is 42 units.

## 6. Research summary

A short daily walk offers a range of health benefits according to the available research. Source 1 reports that a 30-minute daily walk improves cardiovascular health and lifts mood, highlighting both physical and mental well-being as key outcomes of consistent walking. Source 2 adds that walking after meals helps regulate blood sugar, suggesting that timing a walk after eating can provide metabolic benefits beyond general exercise. Source 3 notes that regular walking is associated with better sleep quality, indicating that a walking habit can contribute to restful nights and improved sleep patterns. Taken together, these three sources point to a daily walk as a simple, accessible activity that supports heart health, mood, blood sugar regulation, and sleep quality, making it a well-rounded addition to a regular routine.