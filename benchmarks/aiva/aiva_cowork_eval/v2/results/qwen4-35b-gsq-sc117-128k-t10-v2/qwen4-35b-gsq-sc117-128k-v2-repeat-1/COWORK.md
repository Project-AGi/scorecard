## 1. Short coding task

```python
import csv
from collections import defaultdict


def summarize_csv(path):
    """Summarise a CSV with columns: date,product,units,price."""
    total_revenue = 0.0
    total_units = 0
    units_by_product = defaultdict(int)

    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            units = int(row["units"])
            price = float(row["price"])
            total_units += units
            total_revenue += units * price
            units_by_product[row["product"]] += units

    best_product = max(units_by_product, key=units_by_product.get)
    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

`csv.DictReader` keys each row by the header names, so the code converts `units` and `price` to numbers, accumulates the running totals, and adds each row's units into a per-product tally. `max` with `key=units_by_product.get` then returns the product with the largest tally (if two products tie, the one first seen in the file wins).

## 2. Fix a bug

The divisor is wrong: the loop already sums every element, but the function divides by `len(numbers) - 1`, which under-counts by one and inflates the result. It also breaks on a single-element list (`1 / 0`) and on an empty list (`0 / -1`), so the fix divides by `len(numbers)` directly, with an explicit guard for the empty case.

```python
def average(numbers):
    if not numbers:
        raise ValueError("average() requires at least one number")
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

Across the three regional notes there were 365 units sold and $14,800 in revenue combined. Widget A sold best overall, as it was the top product in North (120 units) and in East (150 units).

## 4. Build a tool

```python
from datetime import datetime, timedelta

PACIFIC_OFFSET = timedelta(hours=-8)   # UTC-8 as specified
FMT = "%Y-%m-%d %H:%M"


def convert_tz(utc_strings):
    """Convert 'YYYY-MM-DD HH:MM' UTC strings to UTC-8 Pacific strings."""
    return [
        (datetime.strptime(s, FMT) - PACIFIC_OFFSET).strftime(FMT)
        for s in utc_strings
    ]
```

Test call:

```python
>>> convert_tz(["2026-01-01 00:30"])
['2025-12-31 16:30']
```

(The offset can roll the date backwards as well as forwards.)

Converting the three requested timestamps:

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific

Note: this uses the fixed UTC−8 offset you specified; it does not model Daylight Saving Time shifts.

## 5. MCP connection

```python
import json
import urllib.request

MCP_URL = "http://localhost:13521/mcp"
PROTOCOL_VERSION = "2025-06-18"


def _parse(body):
    body = body.strip()
    if body.startswith("{"):
        return json.loads(body)
    # Streamable HTTP servers may answer as server-sent events.
    for line in body.splitlines():
        if line.startswith("data:"):
            data = line[len("data:"):].strip()
            if data:
                return json.loads(data)
    raise ValueError(f"no JSON-RPC payload in response: {body!r}")


def _post(payload, session_id=None):
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if session_id:
        headers["Mcp-Session-Id"] = session_id
    req = urllib.request.Request(
        MCP_URL, data=json.dumps(payload).encode("utf-8"), headers=headers
    )
    with urllib.request.urlopen(req) as resp:
        return resp.headers.get("Mcp-Session-Id") or session_id, _parse(resp.read().decode("utf-8"))


# 1. Handshake
session_id, _ = _post({
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": PROTOCOL_VERSION,
        "capabilities": {},
        "clientInfo": {"name": "cowork-agent", "version": "1.0"},
    },
})

# 2. Notify the server that initialisation is complete
_post({"jsonrpc": "2.0", "method": "notifications/initialized"}, session_id)

# 3. Call the inventory tool
session_id, reply = _post({
    "jsonrpc": "2.0",
    "id": 2,
    "method": "tools/call",
    "params": {"name": "lookup_inventory", "arguments": {"product": "Widget A"}},
}, session_id)

for item in reply.get("result", {}).get("content", []):
    if item.get("type") == "text":
        print("Widget A inventory:", item["text"])
```

The MCP `lookup_inventory` tool reports a stock count of **42 units** for Widget A.

## 6. Research summary

The three source notes converge on a single theme: regular walking is linked to several distinct benefits. Source 1 is the most specific about the routine, describing a 30-minute daily walk and reporting two benefits of it — improved cardiovascular health and a lifted mood. Source 2 adds a timing dimension, stating that walking after meals helps regulate blood sugar. Source 3 speaks to a broader pattern rather than a single bout, reporting that regular walking is associated with better sleep quality.

Read together, the sources describe complementary strands of evidence rather than one overlapping claim. Source 1 pairs a cardiovascular benefit with an affective one; Source 2 ties the walk to when it happens, namely after meals; Source 3 links habitual walking to a sleep-related outcome. It is also worth noting what the sources do not establish: apart from the 30-minute duration given in Source 1, none states how long or how often the walking must be, none gives a measured effect size, and Source 3 in particular uses associational language, so its finding is a link between walking and sleep quality rather than proof of a cause. The shared ground is that a walking habit — whether framed as daily, post-meal, or simply regular — is associated with health-related benefits across the areas each source examines.