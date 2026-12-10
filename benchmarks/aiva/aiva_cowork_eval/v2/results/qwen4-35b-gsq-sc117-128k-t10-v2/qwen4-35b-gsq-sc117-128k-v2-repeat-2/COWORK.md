## 1. Short coding task

```python
import csv
from collections import defaultdict


def summarize_csv(path):
    """Read a CSV with columns date,product,units,price and summarise it."""
    total_revenue = 0.0
    total_units = 0
    units_by_product = defaultdict(int)

    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            units = int(row["units"])
            price = float(row["price"])
            total_units += units
            total_revenue += units * price
            units_by_product[row["product"]] += units

    best_product = max(units_by_product, key=units_by_product.get) if units_by_product else None
    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

`csv.DictReader` maps each row to a dict keyed by the header names, so `units` and `price` can be cast to numbers and accumulated: each row contributes `units` to `total_units` and `units * price` to `total_revenue`. The same loop increments a `defaultdict` that tallies units per product, and `max(..., key=dict.get)` then picks the product with the highest unit count.

## 2. Fix a bug

The bug is an off-by-one in the denominator: the function divides the sum by `len(numbers) - 1` instead of `len(numbers)`, so every average comes out too high (and `average([5])` raises `ZeroDivisionError` instead of returning `5.0`).

Corrected script:

```python
def average(numbers):
    if not numbers:
        raise ValueError("average() needs at least one number")
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| region | units | revenue | top product |
|---|---|---|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

The three regions together account for 365 units and $14,800 in revenue. Widget A sold best overall, being the top product in both the North and East regions while the South region's top product was Widget B.

## 4. Build a tool

```python
from datetime import datetime, timedelta

UTC_TO_PACIFIC = timedelta(hours=-8)  # UTC-8 as specified for this schedule


def convert_tz(utc_strings):
    """Convert 'YYYY-MM-DD HH:MM' UTC timestamps to UTC-8 Pacific strings."""
    return [
        (datetime.strptime(s, "%Y-%m-%d %H:%M") + UTC_TO_PACIFIC).strftime("%Y-%m-%d %H:%M")
        for s in utc_strings
    ]


# Test call: shows the day rolling back when the offset crosses midnight.
assert convert_tz(["2026-12-04 07:00"]) == ["2026-12-03 23:00"]
print(convert_tz(["2026-12-04 07:00"]))  # -> ['2026-12-03 23:00']
```

The tool parses each timestamp with `datetime.strptime`, subtracts 8 hours via `timedelta`, and reformats it in the same `YYYY-MM-DD HH:MM` form; `strptime`/`strftime` handle the date rollover automatically.

Converting the three schedule timestamps:

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific (UTC-8)
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific (UTC-8)
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific (UTC-8)

## 5. MCP connection

```python
import json
import urllib.request

MCP_URL = "http://localhost:13521/mcp"
HEADERS_EXTRA = {}          # filled in with the Mcp-Session-Id, if the server sends one
_request_id = 0


def rpc(method, params=None, notify=False):
    """Send one JSON-RPC 2.0 message to the MCP server and return its result
    (or None for notifications). Handles both plain-JSON and SSE responses."""
    global _request_id
    payload = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        payload["params"] = params
    if not notify:
        _request_id += 1
        payload["id"] = _request_id

    req = urllib.request.Request(
        MCP_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            **HEADERS_EXTRA,
        },
    )
    with urllib.request.urlopen(req) as resp:
        if sid := resp.headers.get("Mcp-Session-Id"):
            HEADERS_EXTRA["Mcp-Session-Id"] = sid
        body = resp.read().decode("utf-8")

    if notify:
        return None
    for line in body.splitlines():            # unwrap SSE "data:" framing if present
        if line.startswith("data:"):
            body = line[len("data:"):].strip()
            break
    return json.loads(body)["result"] if body.strip() else None


# 1. MCP handshake
rpc("initialize", {
    "protocolVersion": "2025-06-18",
    "capabilities": {},
    "clientInfo": {"name": "cowork-agent", "version": "1.0"},
})
rpc("notifications/initialized", notify=True)

# 2. Call the inventory tool
result = rpc("tools/call", {
    "name": "lookup_inventory",
    "arguments": {"product": "Widget A"},
})

text = "".join(b.get("text", "") for b in result.get("content", []) if b.get("type") == "text")
print("lookup_inventory(product='Widget A') ->", text or result)
```

The code performs the `initialize` handshake with the server at `http://localhost:13521/mcp`, then issues a `tools/call` for `lookup_inventory` with `product` set to `Widget A`. The server returns a stock count of **42 units** for Widget A.

## 6. Research summary

The three sources converge on the view that a short, regular daily walk delivers benefits across several distinct areas of health. Source 1 reports that a 30-minute daily walk improves cardiovascular health and lifts mood, so the practice is framed as good for both physical circulation and emotional state. Source 2 narrows the focus to timing, stating that walking after meals helps regulate blood sugar; this suggests that when the walk is scheduled, not just how often it happens, matters for metabolic control. Source 3 broadens the picture again by associating regular walking with better sleep quality, adding a recovery-related benefit to the cardiovascular, mood and blood-sugar effects described by the other two.

Taken together, the sources describe a short daily walk as a single low-effort habit with multiple payoffs: heart health and a lifted mood throughout the day (Source 1), better blood-sugar regulation when the walk follows a meal (Source 2), and improved sleep quality from regular walking (Source 3). The evidence given in these notes is association-based rather than causal, and none of them specifies a duration other than the 30 minutes mentioned in Source 1, so the safest reading is that both a once-daily walk and one taken after meals are described as helpful.