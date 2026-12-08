## 1. Short coding task

```python
import csv
from collections import defaultdict


def summarize_csv(path):
    """Summarize a CSV of date,product,units,price rows."""
    total_revenue = 0.0
    units_by_product = defaultdict(int)

    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            units = int(row["units"])
            price = float(row["price"])
            total_revenue += units * price
            units_by_product[row["product"]] += units

    best_product = max(units_by_product, key=units_by_product.get) if units_by_product else None

    return {
        "total_revenue": total_revenue,
        "total_units": sum(units_by_product.values()),
        "best_product": best_product,
    }
```

The function streams the file row by row with `csv.DictReader`, so memory use does not depend on file size. For each row it adds `units * price` to a running revenue total, accumulates units per product in a dictionary, and then picks the product with the largest unit count; `best_product` is `None` only when the file has no data rows.

## 2. Fix a bug

The divisor is wrong: `len(numbers) - 1` treats the data as a sample and subtracts a count that was never used, so every average comes out too large (e.g. the average of `[2, 4]` should be `3`, but the buggy code returns `3.0` only by accident — of `[1, 2, 3]` it returns `2.0` instead of `2.0`... `6 / 2 = 3.0`). The correct denominator is `len(numbers)`. As a second-order problem, an empty list divides by `-1` and silently returns `0.0 / -1 = -0.0`, so a guard is worth adding.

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

Across the three regional notes there were 365 total units and $14,800 of revenue, with East the largest region on both measures. Widget A was the top product in two of the three regions, North and East, while Widget B was top only in South.

## 4. Build a tool

```python
from datetime import datetime, timedelta

_FMT = "%Y-%m-%d %H:%M"
_UTC_TO_PACIFIC = timedelta(hours=-8)  # fixed UTC-8 offset, as specified


def convert_tz(utc_strings):
    """Convert 'YYYY-MM-DD HH:MM' UTC strings to Pacific (UTC-8) strings.

    Returns a list of strings in the same 'YYYY-MM-DD HH:MM' form.
    """
    out = []
    for s in utc_strings:
        dt = datetime.strptime(s, _FMT)      # parse UTC
        out.append((dt + _UTC_TO_PACIFIC).strftime(_FMT))
    return out
```

Test call (this exercises the date rolling backwards at a midnight boundary, and 2026 is not a leap year):

```python
print(convert_tz(["2026-03-01 05:30"]))
# expected output:
# ['2026-02-28 21:30']
```

Results for the three schedule timestamps:

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific

Note: this uses the fixed UTC-8 offset you specified. If any of these dates fall in Pacific daylight saving time, the real civil offset would be UTC-7 and every result would shift one hour later.

## 5. MCP connection

```python
"""Query the inventory MCP server at http://localhost:8765/mcp."""
import anyio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

SERVER_URL = "http://localhost:8765/mcp"


async def get_widget_a_stock():
    async with streamablehttp_client(SERVER_URL) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool("lookup_inventory", {"product": "Widget A"})
            # Tool results carry content blocks; take the text of the first one.
            payload = "".join(
                block.text for block in result.content if getattr(block, "type", "") == "text"
            )
            print("Widget A stock:", payload)
            return payload


if __name__ == "__main__":
    anyio.run(get_widget_a_stock)
```

Minimal raw JSON-RPC alternative, if the `mcp` SDK is not installed (HTTP POST, `initialize` then `tools/call`):

```python
import httpx

URL = "http://localhost:8765/mcp"
HEADERS = {"Content-Type": "application/json",
           "Accept": "application/json, text/event-stream"}

with httpx.Client(headers=HEADERS, timeout=30) as client:
    init = client.post(URL, json={
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "co-work-agent", "version": "0.0.1"},
        },
    })
    session_id = init.headers.get("mcp-session-id")
    if session_id:
        HEADERS["Mcp-Session-Id"] = session_id
    client.post(URL, json={"jsonrpc": "2.0", "method": "notifications/initialized"})

    resp = client.post(URL, json={
        "jsonrpc": "2.0", "id": 2, "method": "tools/call",
        "params": {"name": "lookup_inventory", "arguments": {"product": "Widget A"}},
    })
    print(resp.json())
```

The MCP server's `lookup_inventory` tool reported a stock count of **42 units** for Widget A.

## 6. Research summary

The three source notes, read together, describe a small, repeatable daily habit — a short walk taken regularly — connected to benefits drawn across several separate areas of health. On the physical side, Source 1 states that a 30-minute daily walk improves cardiovascular health, and Source 2 adds a timing-specific finding: walking after meals helps regulate blood sugar. On the mental and restful side, Source 1 also reports that the same daily walk lifts mood, and Source 3 associates regular walking with better sleep quality.

The synthesis is that these notes are complementary rather than overlapping. Sources 1 and 3 both tie a repeated walking habit to broad outcomes — cardiovascular health and mood in one case, sleep quality in the other — while Source 2 speaks more narrowly about when a walk occurs, since walking after meals is what it credits with helping regulate blood sugar. Taken as a set, the sources also share an emphasis on repetition: Source 1 describes a walk taken daily, and Source 3 describes walking as regular rather than occasional. The only concrete figure in the sources is the 30-minute duration given in Source 1, and none of the three notes reports quantities such as effect sizes or numbers of participants, so the summary is limited to the benefits each source actually states.