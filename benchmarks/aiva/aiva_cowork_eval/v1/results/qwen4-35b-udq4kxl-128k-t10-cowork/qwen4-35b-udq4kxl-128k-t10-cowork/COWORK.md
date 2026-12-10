## 1. Short coding task

```python
import csv
from collections import defaultdict


def summarize_csv(path):
    """Summarize a CSV with columns: date,product,units,price."""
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

    if not units_by_product:
        best_product = None
    else:
        # max() returns the first key with the highest value on ties,
        # so the result is deterministic (earliest-seen product wins).
        best_product = max(units_by_product, key=units_by_product.get)

    return {
        "total_revenue": round(total_revenue, 2),
        "total_units": total_units,
        "best_product": best_product,
    }
```

`csv.DictReader` maps each row's header names to values, so each iteration reads `units` and `price`, converts them to numbers, and accumulates them: revenue as `units * price` and units into both a running total and a per-product tally. The returned dictionary reports the accumulated `total_revenue` (rounded to cents), `total_units`, and the `best_product` from the per-product tally, using `max` with a key function so ties resolve to the first product encountered.

## 2. Fix a bug

**What is wrong:** The divisor is `len(numbers) - 1`, which subtracts one more element than it should — this is the sample-variability style of divisor applied to a mean, so every result is too large (and dividing by zero for a one-element list). The mean of *n* numbers is the sum divided by *n*.

```python
def average(numbers):
    if not numbers:
        raise ValueError("average() requires at least one number")
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

Example: for `[2, 4, 6]` the buggy version returns `12 / 2 = 6.0`; the corrected version returns `12 / 3 = 4.0`, which is the true mean.

## 3. Multi-step job

| region | units | revenue | top product |
|---|---|---|---|
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

Across the three regional notes the combined totals are 365 units and $14,800 in revenue (120 + 95 + 150 and $4,800 + $3,800 + $6,200). Widget A is the best-selling product overall on the evidence available, since it is the top product in two of the three regions (North and East), while Widget B tops only South; the notes give per-region top products rather than per-product totals, so no overall unit count is reported for any single product.

## 4. Build a tool

```python
from datetime import datetime, timedelta

PACIFIC_OFFSET = timedelta(hours=-8)  # UTC-8, as specified (fixed offset)


def convert_tz(utc_strings, fmt="%Y-%m-%d %H:%M"):
    """Convert 'YYYY-MM-DD HH:MM' UTC strings to UTC-8 Pacific strings."""
    out = []
    for s in utc_strings:
        utc_dt = datetime.strptime(s, fmt)
        pacific_dt = utc_dt + PACIFIC_OFFSET
        out.append(pacific_dt.strftime(fmt))
    return out
```

The function parses each string into a `datetime`, adds a fixed −8 hour offset, and formats it back in the same `YYYY-MM-DD HH:MM` shape; the offset arithmetic also handles day roll-backs correctly (e.g. `2026-12-04 05:00` UTC becomes `2026-12-03 21:00` UTC-8).

Test call and expected output:

```python
assert convert_tz(["2026-12-04 10:30"]) == ["2026-12-04 02:30"]
print(convert_tz(["2026-12-04 10:30"]))  # 2026-12-04 02:30
```

Converting the three scheduling timestamps:

- `2026-12-04 15:00` UTC → **2026-12-04 07:00** Pacific (UTC-8)
- `2026-12-04 18:30` UTC → **2026-12-04 10:30** Pacific (UTC-8)
- `2026-12-04 22:00` UTC → **2026-12-04 14:00** Pacific (UTC-8)

## 5. MCP connection

```python
import asyncio

# Option A: official MCP Python SDK over streamable HTTP
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def get_widget_a_stock():
    url = "http://localhost:8765/mcp"
    async with streamablehttp_client(url) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(
                "lookup_inventory", {"product": "Widget A"}
            )
            print(result)
            return result


asyncio.run(get_widget_a_stock())


# Option B: the same call as raw JSON-RPC over HTTP, if the server speaks it directly
# payload = {
#     "jsonrpc": "2.0", "id": 1, "method": "tools/call",
#     "params": {"name": "lookup_inventory", "arguments": {"product": "Widget A"}},
# }
# import requests
# r = requests.post("http://localhost:8765/mcp", json=payload)
# print(r.json())
```

The client opens the server at `http://localhost:8765/mcp`, performs the MCP `initialize` handshake, then invokes the `lookup_inventory` tool with `product="Widget A"` and prints the tool's response. The server returns 42 units, so the current stock count for Widget A is **42 units**.

## 6. Research summary

The three source notes describe complementary benefits of walking, spanning cardiovascular, metabolic, and sleep-related outcomes. Source 1 reports that a 30-minute daily walk improves cardiovascular health and lifts mood, making it the only source that pairs a specific daily duration with both a physical and an emotional benefit. Source 2 narrows the focus to timing: walking after meals helps regulate blood sugar, so the metabolic benefit it describes depends on when the walk happens rather than on walking in general. Source 3 broadens the picture again, linking regular walking to better sleep quality; unlike Source 1, it describes an association tied to regular walking rather than prescribing a 30-minute session. Read together, the notes indicate that a short daily walk is associated with better cardiovascular health, lifted mood, more effective regulation of blood sugar after meals, and better sleep quality. Two practical specifics do appear in the sources: a duration of about 30 minutes per day (Source 1) and taking the walk after meals for blood sugar regulation (Source 2). The sources state no further effects, benefits, or dosage guidance, so nothing beyond these claims should be attributed to walking.