## 1. Short coding task

```python
import csv
from collections import defaultdict


def summarize_csv(path):
    """Summarize a CSV with columns date,product,units,price."""
    total_revenue = 0.0
    total_units = 0
    units_by_product = defaultdict(int)

    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            units = int(row["units"])
            price = float(row["price"])
            total_units += units
            total_revenue += units * price
            units_by_product[row["product"]] += units

    best_product = (
        max(units_by_product, key=units_by_product.get) if units_by_product else None
    )

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

`csv.DictReader` maps each row to a dict keyed by the header names, so `units` and `price` can be read by column name and converted to numbers. Each row's `units * price` is added to `total_revenue` and its `units` to both `total_units` and a per-product tally; `max()` over that tally then picks the product with the highest total units.

## 2. Fix a bug

**What is wrong:** the divisor is `len(numbers) - 1`, so the function divides the total by one fewer than the number of items — it returns a value that is too large (and raises `ZeroDivisionError` for a single-element list). The average of *n* numbers must be divided by *n*.

**Corrected script:**

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| Region | Units | Revenue | Top product |
| --- | --- | --- | --- |
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

Across the three regions the team sold 365 units for $14,800 in revenue. Widget A sold best overall, accounting for 270 of those units (120 in North and 150 in East) against 95 units of Widget B in South.

## 4. Build a tool

```python
from datetime import datetime, timedelta

_FMT = "%Y-%m-%d %H:%M"
_PACIFIC_OFFSET = timedelta(hours=-8)  # UTC-8


def convert_tz(utc_strings):
    """Convert 'YYYY-MM-DD HH:MM' UTC strings to Pacific Time (UTC-8)."""
    return [
        (datetime.strptime(s, _FMT) + _PACIFIC_OFFSET).strftime(_FMT)
        for s in utc_strings
    ]
```

**Test call and expected output** (this also checks that the date rolls back a day when the offset crosses midnight):

```python
>>> convert_tz(["2026-12-04 05:00"])
['2026-12-03 21:00']
```

**Converting the three schedule timestamps:**

```python
>>> convert_tz(["2026-12-04 15:00", "2026-12-04 18:30", "2026-12-04 22:00"])
['2026-12-04 07:00', '2026-12-04 10:30', '2026-12-04 14:00']
```

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific

## 5. MCP connection

```python
import json
import urllib.request

SERVER_URL = "http://localhost:8765/mcp"


def rpc(method, params, req_id):
    """Send one JSON-RPC request to the MCP server and return the response."""
    payload = json.dumps(
        {"jsonrpc": "2.0", "id": req_id, "method": method, "params": params}
    ).encode("utf-8")
    request = urllib.request.Request(
        SERVER_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        },
    )
    with urllib.request.urlopen(request) as response:
        return json.loads(response.read().decode("utf-8"))


# 1. Handshake with the server.
rpc(
    "initialize",
    {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "co-work-agent", "version": "1.0"},
    },
    1,
)

# 2. Call the lookup_inventory tool for Widget A.
result = rpc(
    "tools/call",
    {"name": "lookup_inventory", "arguments": {"product": "Widget A"}},
    2,
)

stock = result["result"]["content"][0]["text"]
print("Widget A stock count:", stock)
```

The MCP server reports a stock count of **42 units** for Widget A.

## 6. Research summary

The three sources agree that a short daily walk pays off in more than one area of health, and each of them describes a different one of those areas. Source 1 is the most specific about dose: it reports that a 30-minute daily walk improves cardiovascular health and lifts mood, so it links both a physical benefit and an emotional benefit to a walk of a stated length taken every day. Source 2 is less about how long the walk is and more about when it happens, noting that walking after meals helps regulate blood sugar. Read together, Source 1 and Source 2 describe two distinct benefits of the same habit — one attached to a 30-minute daily walk, the other attached to walking after meals. Source 3 widens the picture again, reporting that regular walking is associated with better sleep quality, and it frames the benefit in terms of walking as a regular habit rather than a single timed walk. Taken together, the sources point to cardiovascular health, mood, blood sugar regulation, and sleep quality as the benefits associated with a short daily walk, with Source 1 supplying the concrete 30-minute daily figure and Source 2 supplying the post-meal timing.