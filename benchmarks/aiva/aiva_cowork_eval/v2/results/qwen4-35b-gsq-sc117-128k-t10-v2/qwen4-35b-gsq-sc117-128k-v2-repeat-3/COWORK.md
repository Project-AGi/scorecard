## 1. Short coding task

```python
import csv
from collections import defaultdict


def summarize_csv(path):
    """Read a CSV with columns date,product,units,price and summarise it."""
    total_revenue = 0.0
    total_units = 0
    units_by_product = defaultdict(int)

    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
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

`csv.DictReader` maps each row's header names to values, so units and price are looked up by column name rather than position; revenue and units are accumulated as each row is read, while a `defaultdict` accumulates units per product. At the end, `max` over the accumulated counts picks the product with the most units.

## 2. Fix a bug

The divisor is wrong: the loop already totals every element of `numbers`, but the function divides by `len(numbers) - 1`, so it divides the sum by one too few items (a Bessel-style correction applied to what is a plain mean, which also breaks for a single-element list by dividing by zero). The fix is to divide by `len(numbers)`.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)


print(average([2, 4, 6]))      # 4.0
print(average([5]))            # 5.0
```

## 3. Multi-step job

| Region | Units | Revenue | Top product |
|---|---|---|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |
| **Total** | **365** | **$14,800** | — |

Across the three regions, 365 units were sold for a combined revenue of $14,800. Widget A sold best overall, being the top product in both the North and the East regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta

UTC_TO_PACIFIC = timedelta(hours=-8)
FMT = "%Y-%m-%d %H:%M"


def convert_tz(utc_strings):
    """Convert 'YYYY-MM-DD HH:MM' UTC timestamp strings to UTC-8 Pacific strings."""
    return [(datetime.strptime(s, FMT) + UTC_TO_PACIFIC).strftime(FMT)
            for s in utc_strings]


# Test call — shows the date rolling back a day when the time goes negative.
print(convert_tz(["2026-01-01 03:15"]))
# Expected output: ['2025-12-31 19:15']
```

The tool parses each string with `datetime.strptime`, shifts it back by eight hours (adding a negative timedelta), and re-formats it with the same `YYYY-MM-DD HH:MM` pattern, so a value such as `2026-01-01 03:15` correctly becomes `2025-12-31 19:15`.

Converting the three requested timestamps:

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific

## 5. MCP connection

```python
import json
import urllib.request

MCP_URL = "http://localhost:13521/mcp"
_session_id = None  # captured from the server's Mcp-Session-Id response header


def _rpc(payload, notify=False):
    global _session_id
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if _session_id:
        headers["Mcp-Session-Id"] = _session_id

    req = urllib.request.Request(MCP_URL, data=json.dumps(payload).encode(), headers=headers)
    with urllib.request.urlopen(req) as resp:
        _session_id = resp.headers.get("Mcp-Session-Id", _session_id)
        raw = resp.read().decode("utf-8").strip()

    if notify or not raw:
        return None
    for line in raw.splitlines():           # accept plain JSON or SSE framing
        if line.startswith("data:"):
            raw = line[len("data:"):].strip()
            break
    return json.loads(raw)


# 1. Handshake: initialise the session, then confirm it.
_rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize",
      "params": {"protocolVersion": "2025-06-18",
                 "capabilities": {},
                 "clientInfo": {"name": "cowork-agent", "version": "1.0"}}})
_rpc({"jsonrpc": "2.0", "method": "notifications/initialized"}, notify=True)

# 2. Call the inventory tool.
response = _rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                 "params": {"name": "lookup_inventory",
                            "arguments": {"product": "Widget A"}}})

for item in response["result"]["content"]:
    print(item.get("text", ""))
```

The MCP server reports that Widget A has a stock count of 42 units.

## 6. Research summary

The three source notes agree that walking, taken daily and in modest durations, is linked to benefits for several distinct aspects of health. On the physical side, Source 1 reports that a 30-minute daily walk improves cardiovascular health, and Source 2 adds a more specific metabolic effect: walking after meals helps regulate blood sugar. Together these indicate a routine walking habit is associated with both heart health and steadier glucose handling around meals. The sources also describe non-cardiovascular benefits. Source 1 states that the daily walk lifts mood, so the reported gains are not confined to physical measures but extend to how a person feels. Source 3 links regular walking to better sleep quality, meaning the same walking habit is associated with a good night's rest as well as with better cardiovascular health and blood sugar regulation. Taken together, the notes describe one low-effort activity — walking each day, whether as a 30-minute walk or after meals — that is associated with improved cardiovascular health, better blood sugar regulation, lifted mood, and better sleep quality. No claims beyond those stated in Source 1, Source 2, and Source 3 are asserted here, and the sources are framed as associations and reported effects rather than as a unified causal explanation, since none of the three notes supplies one.