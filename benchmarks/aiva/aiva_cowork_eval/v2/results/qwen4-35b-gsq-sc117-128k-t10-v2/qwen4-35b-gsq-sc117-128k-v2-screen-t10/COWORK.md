## 1. Short coding task

```python
import csv


def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = {}

    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            units = int(row["units"])
            price = float(row["price"])
            total_units += units
            total_revenue += units * price
            units_by_product[row["product"]] = (
                units_by_product.get(row["product"], 0) + units
            )

    best_product = max(units_by_product, key=units_by_product.get)

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

`csv.DictReader` reads the file as a dictionary per row, so each row's `units` and `price` are converted to numbers and accumulated into running totals, while a `units_by_product` dictionary sums the units per product. The product with the highest summed units is then selected with `max(..., key=...)` and returned alongside the two totals.

## 2. Fix a bug

The loop computes the correct sum, but the divisor is `len(numbers) - 1`, which is one too small: it averages over the wrong count. For `[1, 2, 3]` it returns `3.0` instead of `2.0`, and for a single-element list it raises `ZeroDivisionError` instead of returning that element.

```python
def average(numbers):
    if not numbers:
        raise ValueError("average() requires a non-empty list")
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)


print(average([1, 2, 3]))    # 2.0
print(average([5]))          # 5.0
```

The only change to the arithmetic is `total / len(numbers)`; the guard is optional but makes the empty-list case explicit rather than an obscure division error.

## 3. Multi-step job

| Region | Units | Revenue | Top product |
|---|---|---|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

The three regional notes account for 365 units and $14,800 of revenue in total. Widget A sold best overall, being the top product in both the North and East regions and therefore the highest-selling product across the combined notes.

## 4. Build a tool

```python
from datetime import datetime, timedelta

# Pacific Time is treated as UTC-8 for this schedule.
PACIFIC_OFFSET = timedelta(hours=8)


def convert_tz(utc_strings, fmt="%Y-%m-%d %H:%M", offset=PACIFIC_OFFSET):
    """Convert UTC 'YYYY-MM-DD HH:MM' strings to Pacific (UTC-8) strings."""
    results = []
    for value in utc_strings:
        utc_dt = datetime.strptime(value.strip(), fmt)
        results.append((utc_dt - offset).strftime(fmt))
    return results
```

Subtracting a `timedelta` from a `datetime` handles day and month rollover automatically, so a UTC time before 08:00 correctly falls on the previous Pacific date.

Test call:

```python
print(convert_tz(["2026-01-01 03:30"]))
# ['2025-12-31 19:30']
```

Converting the three schedule timestamps:

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific

## 5. MCP connection

```python
import json
import requests

MCP_URL = "http://localhost:13521/mcp"
HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream",
}


def _extract_json(text):
    # Handle a plain JSON body or a streamable-HTTP "data: {...}" event body.
    for line in text.splitlines():
        if line.startswith("data:"):
            return json.loads(line[len("data:"):].strip())
    return json.loads(text)


def call(payload, session_id=None):
    headers = dict(HEADERS)
    if session_id:
        headers["MCP-Session-Id"] = session_id
    resp = requests.post(MCP_URL, headers=headers,
                         data=json.dumps(payload), timeout=30)
    resp.raise_for_status()
    return resp, _extract_json(resp.text)


# 1. Handshake.
resp, init = call({
    "jsonrpc": "2.0", "id": 1, "method": "initialize",
    "params": {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {"name": "cowork-agent", "version": "1.0"},
    },
})
session_id = resp.headers.get("MCP-Session-Id")

# 2. Mark the session initialised.
call({"jsonrpc": "2.0", "method": "notifications/initialized"}, session_id)

# 3. Call the inventory tool.
_, result = call({
    "jsonrpc": "2.0", "id": 2, "method": "tools/call",
    "params": {"name": "lookup_inventory", "arguments": {"product": "Widget A"}},
}, session_id)

content = result["result"]["content"]
print("Widget A stock count:", content[0]["text"])
```

The MCP server reports a stock count of 42 units for Widget A.

## 6. Research summary

Taken together, the three sources describe a short daily walk as one habit associated with benefits in several distinct areas. The most detailed source is Source 1, which specifies a 30-minute walk each day and reports two effects: improved cardiovascular health and a lifted mood. It is the only source that ties an explicit daily duration to an outcome, and the only one that pairs a physical benefit with an affective one. Source 2 is narrower and is defined by timing rather than by overall activity: it states that walking after meals helps regulate blood sugar, so its claim concerns when a walk occurs relative to eating rather than walking in general. Source 3 addresses sleep, reporting that regular walking is associated with better sleep quality; its wording is associational, so it links walking to better sleep without establishing a cause. Read as a set, the sources point to four areas in which a daily walk is described as beneficial — cardiovascular health, mood, blood sugar regulation after meals, and sleep quality — with the papers differing in specificity: Source 1 gives a duration, Source 2 gives a timing condition, and Source 3 reports an association with no stated duration or timing.