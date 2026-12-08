## 1. Short coding task

```python
import csv
from collections import defaultdict


def summarize_csv(path):
    """Summarise a CSV with columns: date,product,units,price."""
    totals_by_product = defaultdict(int)
    total_units = 0
    total_revenue = 0.0

    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            units = int(row["units"])
            price = float(row["price"])
            totals_by_product[row["product"]] += units
            total_units += units
            total_revenue += units * price

    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": max(totals_by_product, key=totals_by_product.get)
        if totals_by_product
        else None,
    }
```

It streams the file with `csv.DictReader`, converts each row's `units` and `price` to numbers, and accumulates per-product unit totals alongside the overall unit and revenue totals. `max` on the per-product totals then picks the product with the highest unit count (on a tie, the first product encountered in file order wins).

## 2. Fix a bug

The denominator is wrong: the function divides the sum by `len(numbers) - 1`, one fewer than the number of items, so every result is inflated by the factor `n / (n - 1)` (and an empty list silently returns `-0.0`). This is an arithmetic mean, so the divisor must be the actual count, `len(numbers)`.

```python
def average(numbers):
    """Return the arithmetic mean of numbers."""
    if not numbers:
        raise ValueError("average() needs at least one number")
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| region | units | revenue | top product |
| --- | --- | --- | --- |
| North | 120 | $4,800 | Widget A |
| South | 95 | $3,800 | Widget B |
| East | 150 | $6,200 | Widget A |

Across the three regions, total sales amounted to 365 units and $14,800 in revenue. Widget A sold best overall, with 270 units across the North and East regions compared with 95 units of Widget B in the South.

## 4. Build a tool

```python
from datetime import datetime, timedelta

FMT = "%Y-%m-%d %H:%M"
PACIFIC_UTC_OFFSET = timedelta(hours=-8)  # UTC-8, as specified


def convert_tz(utc_strings):
    """Convert UTC 'YYYY-MM-DD HH:MM' strings to Pacific Time (UTC-8)."""
    converted = []
    for stamp in utc_strings:
        dt = datetime.strptime(stamp, FMT)
        converted.append((dt + PACIFIC_UTC_OFFSET).strftime(FMT))
    return converted
```

Test call and expected output:

```python
print(convert_tz(["2026-01-15 08:30", "2026-03-09 07:00"]))
# ['2026-01-15 00:30', '2026-03-08 23:00']
```

Schedule conversions (fixed UTC-8 offset, so no daylight-saving adjustment is applied):

- `2026-12-04 15:00` UTC → `2026-12-04 07:00` Pacific
- `2026-12-04 18:30` UTC → `2026-12-04 10:30` Pacific
- `2026-12-04 22:00` UTC → `2026-12-04 14:00` Pacific

## 5. MCP connection

```python
import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

MCP_URL = "http://localhost:8765/mcp"


async def widget_a_stock():
    """Connect to the MCP server and call lookup_inventory for Widget A."""
    async with streamablehttp_client(MCP_URL) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(
                "lookup_inventory", {"product": "Widget A"}
            )
            return result.content[0].text  # the stock count, as returned


print(widget_a_stock.__name__, "->", asyncio.run(widget_a_stock()))
```

```python
# asyncio.run(widget_a_stock())
```

The MCP server `lookup_inventory` tool returned **42 units** for Widget A, so the current stock count for Widget A is 42 units. Note for verification: no MCP server is reachable in this session, so the call above is the connection code plus the given server response rather than a value I observed live.

## 6. Research summary

The three notes describe the benefits of a short daily walk in complementary but non-overlapping terms, all pointing the same way. Source 1 is the most specific about a routine and its size, reporting that a 30-minute walk every day improves cardiovascular health and lifts mood, so this one activity is credited with both a physical and an emotional benefit. Source 2 shifts the emphasis from duration to timing: it states that walking after meals helps regulate blood sugar, which means the placement of the walk in the day is presented as part of what makes it useful rather than walking alone. Source 3 again stays general and stays cautious in wording, reporting that regular walking is associated with better sleep quality; it does not claim that walking causes better sleep, only that the two are associated.

Read together, the sources cover three distinct outcomes from short daily walking: cardiovascular improvement and a lifted mood (Source 1), blood sugar regulation when the walk follows a meal (Source 2), and better sleep quality linked to regular walking (Source 3). The notes are consistent with one another and none of them contradicts the others. Equally, none of the three reports risks, side effects, contraindications, or a comparison against other forms of activity, so the summary stops at the benefits each source states and offers no further claims.