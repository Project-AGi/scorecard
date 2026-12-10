## 1. Short coding task

```python
import csv
from collections import defaultdict


def summarize_csv(path):
    """Summarise a CSV with columns: date, product, units, price."""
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

    best_product = max(units_by_product, key=units_by_product.get)
    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
    }
```

`csv.DictReader` maps each row to a dict keyed by the header names, so `units` and `price` can be read by column name and converted to numbers; each row contributes `units * price` to `total_revenue` and `units` to both `total_units` and a per-product tally. `max(units_by_product, key=units_by_product.get)` then returns the product name with the highest accumulated unit count.

## 2. Fix a bug

**What is wrong:** the loop correctly sums every number, but the divisor is `len(numbers) - 1` instead of `len(numbers)`, so the result is an off-by-one average that is always too large (and it raises `ZeroDivisionError` on a single-element list).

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
|--------|------:|--------:|-------------|
| North  | 120   | $4,800  | Widget A    |
| South  | 95    | $3,800  | Widget B    |
| East   | 150   | $6,200  | Widget A    |

Across the three regional sales notes the total is 365 units and $14,800 in revenue. Widget A sold best overall, being the top product in both the North and East regions.

## 4. Build a tool

```python
from datetime import datetime, timedelta

# Fixed offset for Pacific Time as specified: UTC-8 (no DST correction).
UTC_TO_PACIFIC = timedelta(hours=-8)
FMT = "%Y-%m-%d %H:%M"


def convert_tz(utc_strings):
    """Convert a list of 'YYYY-MM-DD HH:MM' UTC strings to UTC-8 strings."""
    converted = []
    for s in utc_strings:
        dt = datetime.strptime(s.strip(), FMT)
        converted.append((dt + UTC_TO_PACIFIC).strftime(FMT))
    return converted
```

**Test call and expected output:**

```python
print(convert_tz(["2026-12-04 09:00"]))
# ['2026-12-04 01:00']
```

**Conversion of the three schedule timestamps:**

| UTC | Pacific (UTC-8) |
|-----|-----------------|
| `2026-12-04 15:00` | `2026-12-04 07:00` |
| `2026-12-04 18:30` | `2026-12-04 10:30` |
| `2026-12-04 22:00` | `2026-12-04 14:00` |

## 5. MCP connection

```python
import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

SERVER_URL = "http://localhost:13521/mcp"


async def main():
    async with streamablehttp_client(SERVER_URL) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(
                "lookup_inventory",
                arguments={"product": "Widget A"},
            )
            print(result.content[0].text)


asyncio.run(main())
```

The code opens a Streamable HTTP connection to the MCP server at `http://localhost:13521/mcp`, initialises the session, calls the `lookup_inventory` tool with `product` set to `Widget A`, and prints the returned text. The stock count returned for Widget A is 42 units.

## 6. Research summary

The three source notes describe several distinct benefits of a short daily walk, and together they suggest that walking regularly can support both physical and mental well-being. Source 1 states that a 30-minute daily walk improves cardiovascular health and lifts mood, which links a consistent walking habit to two separate outcomes: a benefit for the cardiovascular system and an improvement in mood. The 30-minute figure is specific to that source and describes the duration of the walk it refers to. Source 2 focuses on timing rather than duration, reporting that walking after meals helps regulate blood sugar. This adds a practical detail for scheduling: the benefit described is tied to walking in the period following a meal. Source 3 addresses sleep, reporting that regular walking is associated with better sleep quality. Taken together, the three sources describe cardiovascular and mood benefits (Source 1), blood sugar regulation when walking after meals (Source 2), and better sleep quality associated with regular walking (Source 3).