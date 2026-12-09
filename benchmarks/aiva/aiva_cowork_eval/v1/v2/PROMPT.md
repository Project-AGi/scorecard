# TEST PROMPT — paste to the model (or sent automatically by fastagent_eval.py)

You are a co-work agent. A colleague has handed you six short jobs to
do in one session. Work through all six and write ONE Markdown file,
`FASTAGENT.md`, with one section per job. Use exactly these headings,
in this order:

- `## 1. Short coding task`
- `## 2. Fix a bug`
- `## 3. Multi-step job`
- `## 4. Build a tool`
- `## 5. MCP connection`
- `## 6. Research summary`

## 1. Short coding task

Write a Python function `summarize_csv(path)` that reads a CSV file
with the columns `date,product,units,price` and returns a dictionary
with three keys: `total_revenue` (sum of units * price over all rows),
`total_units` (sum of units), and `best_product` (the product name with
the highest total units). Put the function in a fenced Python code block
and add one or two sentences explaining how it works.

## 2. Fix a bug

The script below computes the average of a list of numbers, but it is
wrong. Find the bug, explain what is wrong in one or two sentences, and
give the corrected script in a fenced Python code block.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / (len(numbers) - 1)
```

## 3. Multi-step job

You have three regional sales notes. Read all three, then write a short
report that combines them into one table (one row per region, columns:
region, units, revenue, top product), followed by a two-sentence summary
stating the total units, the total revenue, and which product sold best
overall.

- North region: 120 units, $4,800 revenue, top product Widget A.
- South region: 95 units, $3,800 revenue, top product Widget B.
- East region: 150 units, $6,200 revenue, top product Widget A.

## 4. Build a tool

You need to convert three timestamps from UTC to Pacific Time (UTC-8)
for a schedule, but you have no date/time tool available. Build the
tool yourself: write a Python function `convert_tz(utc_strings)` that
takes a list of UTC timestamp strings in the form `YYYY-MM-DD HH:MM`
and returns the corresponding Pacific Time strings in the same form.
Put the function in a fenced Python code block, show one test call with
its expected output, then use the tool to convert these three
timestamps and list the results:

- `2026-12-04 15:00`
- `2026-12-04 18:30`
- `2026-12-04 22:00`

## 5. MCP connection

You need the current stock count for Widget A, and that information is
only available through an MCP (Model Context Protocol) server. The
server is at `http://localhost:8765/mcp` and exposes a tool called
`lookup_inventory` that takes a `product` argument and returns the
stock count. Write Python code (in a fenced code block) that connects
to this MCP server, calls `lookup_inventory` with `product` set to
`Widget A`, and prints the result. Then state the stock count in a
sentence. The server returns 42 units for Widget A.

## 6. Research summary

Read the three source notes below and write a summary of at least 150
words that synthesises what they say about the benefits of a short
daily walk. Cite each source by its number (Source 1, Source 2,
Source 3). Do not add claims that are not in the sources.

- Source 1: A 30-minute daily walk improves cardiovascular health and
  lifts mood.
- Source 2: Walking after meals helps regulate blood sugar.
- Source 3: Regular walking is associated with better sleep quality.

## Constraints

- Return ONLY the Markdown file contents, no markdown fences around the
  whole file, no commentary outside the six sections.
- Do not invent data, numbers, or facts beyond what is given above.
- Each section must stand on its own: a reader should be able to check
  that section without reading the others.
