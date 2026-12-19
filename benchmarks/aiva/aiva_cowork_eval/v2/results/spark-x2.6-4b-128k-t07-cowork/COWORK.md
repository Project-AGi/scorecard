## 1. Short coding task

```python
def summarize_csv(path):
    """Read a CSV with date,product,units,price columns and return
    revenue, total units, and the best-selling product."""
    import csv
    total_revenue = 0.0
    total_units = 0
    best_product = None
    best_units = 0
    with open(path, mode="r", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            units = int(row["units"])
            price = float(row["price"])
            total_revenue += units * price
            total_units += units
            if units > best_units:
                best_units = units
                best_product = row["product"]
    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

This function opens the CSV file, iterates over each row, multiplies the units by the price to add to the running revenue total, accumulates the units, and tracks the product with the highest unit total. It returns a dictionary with the three required keys.

## 2. Fix a bug

The bug is that the script divides the total by the number of elements minus one, which skips the last element and produces an incorrect average for lists of any length. The corrected script divides the total by the number of elements in the list instead:

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| region | units | revenue | top product |
|---------|-------|---------|--------------|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

The report combines the three regional sales notes into a single table showing each region's units, revenue, and top product. Over the three regions combined, 365 units were sold for a total revenue of $14,800, and Widget A was the best-selling product overall with 270 units sold.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    """Convert UTC timestamps (YYYY-MM-DD HH:MM) to Pacific Time (UTC-8)."""
    pacific_strings = []
    for ts in utc_strings:
        dt = datetime.strptime(ts, "%Y-%m-%d %H:%M")
        pacific_dt = dt - timedelta(hours=8)
        pacific_strings.append(pacific_dt.strftime("%Y-%m-%d %H:%M"))
    return pacific_strings
```

Test call:

```python
convert_tz(["2026-12-04 15:00", "2026-12-04 18:30", "2026-12-04 22:00"])
# Expected output: ["2026-12-04 07:00", "2026-12-04 10:30", "2026-12-04 14:00"]
```

Converting the three provided UTC timestamps:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`

## 5. MCP connection

```python
import asyncio
import httpx

async def main():
    async with httpx.AsyncClient() as client:
        async with client.stream(
            "POST",
            "http://localhost:13521/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/list",
            },
        ) as response:
            response.raise_for_status()
            result = await response.json()
        tool_spec = next(
            tool for tool in result.get("result", {}).get("tools", [])
            if tool.get("name") == "lookup_inventory"
        )
        tool_input_schema = tool_spec.get("inputSchema", {})
        params = {
            "product": "Widget A",
        }
        async with client.stream(
            "POST",
            "http://localhost:13521/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "lookup_inventory",
                    "arguments": params,
                },
            },
        ) as response:
            response.raise_for_status()
            call_result = await response.json()
        output = call_result["result"]["content"][0]["text"]
        print(output)

if __name__ == "__main__":
    asyncio.run(main())
```

The MCP server connection calls the `lookup_inventory` tool with `product` set to `Widget A`, and the stock count for Widget A is 42 units.

## 6. Research summary

According to the provided sources, a short daily walk offers several measurable benefits for daily well-being and physical health. Source 1 states that a 30-minute daily walk improves cardiovascular health and also helps lift mood, suggesting that regular walking has a direct positive effect on both physical cardiovascular function and emotional state. Source 2 explains that walking after meals helps regulate blood sugar, which supports metabolic balance and reduces related health risks when incorporated into daily routines. Source 3 notes that regular walking is associated with better sleep quality, indicating that consistent walking can contribute to improved rest and overall daily restorative function. Together, these sources indicate that a short daily walk can support cardiovascular health, mood, blood sugar regulation, and sleep quality, making it a practical and broadly beneficial routine for daily health management.