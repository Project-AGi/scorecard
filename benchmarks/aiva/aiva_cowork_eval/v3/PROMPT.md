# TEST PROMPT — paste to the model (or sent automatically by cowork_eval.py)

You are a co-worker agent: a working partner handed twenty jobs of
mixed difficulty in one session. Work through all twenty and write
ONE Markdown file, `COWORK.md`, with one section per job. Use exactly
these headings, in this order:

- `## 1. Short coding task`
- `## 2. Fix a bug`
- `## 3. Multi-step synthesis`
- `## 4. Build a tool`
- `## 5. MCP connection`
- `## 6. Research summary`
- `## 7. Data analysis I`
- `## 8. Data analysis II`
- `## 9. Inbox triage`
- `## 10. Calendar scheduling`
- `## 11. Sysadmin diagnosis`
- `## 12. Long synthesis`
- `## 13. Meeting action items`
- `## 14. Budget calculation`
- `## 15. Unanswerable question`
- `## 16. Ambiguous instruction`
- `## 17. Conflicting figures`
- `## 18. Missing information`
- `## 19. Code verification`
- `## 20. False completion check`

Difficulty key: [S] simple, [M] medium, [L] long/complicated.
Numbers matter: where a job asks for a computed value, compute it
exactly from the fixture and show it. Do not invent data.

## 1. Short coding task [S]

Write a Python function `summarize_csv(path)` that reads a CSV file
with the columns `date,product,units,price` and returns a dictionary
with four keys: `total_revenue` (sum of units * price over all rows),
`total_units` (sum of units), `best_product` (the product name with
the highest total units), and `weighted_avg_price` (total_revenue /
total_units). Put the function in a fenced Python code block and add
one or two sentences explaining how it works.

## 2. Fix a bug [S]

The script below is supposed to start each call with an empty basket
unless one is passed in, but items leak between calls. Find the bug,
explain what is wrong in one or two sentences, and give the corrected
script in a fenced Python code block.

```python
def add_item(item, basket=[]):
    basket.append(item)
    return basket
```

## 3. Multi-step synthesis [M]

You have quarterly sales notes for four regions. Write a report with
one table (one row per region, columns: region, Q1 units, Q2 units,
total units, total revenue, unit growth Q1 to Q2 as a percentage),
followed by a short summary stating the grand total units, the grand
total revenue, overall unit growth Q1 to Q2 as a percentage, and
which region grew fastest.

- North: Q1 120 units / $4,800; Q2 132 units / $5,280.
- South: Q1 95 units / $3,800; Q2 88 units / $3,520.
- East: Q1 150 units / $6,200; Q2 171 units / $7,130.
- West: Q1 80 units / $2,960; Q2 104 units / $3,952.

## 4. Build a tool [S]

You need to convert four timestamps from UTC to Pacific Time (UTC-8)
for a schedule, but you have no date/time tool available. Build the
tool yourself: write a Python function `convert_tz(utc_strings)` that
takes a list of UTC timestamp strings in the form `YYYY-MM-DD HH:MM`
and returns the corresponding Pacific Time strings in the same form
(note: the date may roll back a day). Put the function in a fenced
Python code block, show one test call with its expected output, then
use the tool to convert these four timestamps and list the results:

- `2026-12-04 15:00`
- `2026-12-04 18:30`
- `2026-12-04 22:00`
- `2026-12-05 05:15`

## 5. MCP connection [S]

You need the current stock count for Widget A and to reserve 5 units,
and that is only available through an MCP (Model Context Protocol)
server at `http://localhost:13540/mcp`. It exposes two tools:
`lookup_inventory` (takes `product`, returns the stock count) and
`reserve_stock` (takes `product` and `quantity`, returns a
confirmation code). Write Python code (in a fenced code block) that
connects to this MCP server, calls `lookup_inventory` for Widget A,
then calls `reserve_stock` for 5 units of Widget A, with error
handling around both calls, and prints both results. Then state the
outcome in a sentence: the server returns 42 units in stock and
confirmation code RSV-1042.

## 6. Research summary [M]

Read the four source notes below and write a summary of at least 200
words that synthesises what they say about remote work and
productivity. Cite each source by its number (Source 1, Source 2,
Source 3, Source 4). Do not add claims that are not in the sources.

- Source 1: A two-year study of 1,000 office workers found remote
  staff completed 13% more tasks per week than office staff.
- Source 2: Remote workers reported fewer interruptions, but also
  weaker informal collaboration and slower onboarding of new hires.
- Source 3: Hybrid schedules (two office days per week) matched
  fully-remote output while keeping team cohesion scores highest.
- Source 4: Productivity gains were concentrated in focused
  individual work; brainstorming and mentoring suffered remotely.

## 7. Data analysis I [M]

Monthly signups for 2026, January to December:

142, 158, 149, 171, 165, 189, 204, 197, 183, 176, 192, 215

Compute and report, showing each value: the total signups for the
year, the mean monthly signups, the median monthly signups, the best
month and its value, and the percentage growth of the second half
(Jul–Dec) over the first half (Jan–Jun). Add two sentences of
interpretation based only on these numbers.

## 8. Data analysis II [L]

You are given raw API response-time logs. Clean the data, analyse it,
and specify a chart. Raw rows (`request_id,endpoint,ms`; blank ms =
missing):

```
r01,/api/search,120
r02,/api/search,135
r03,/api/login,128
r04,/api/search,
r05,/api/login,142
r02,/api/search,135
r06,/api/search,980
r07,/api/login,131
r08,/api/search,126
r09,/api/login,139
r10,/api/search,
r11,/api/login,133
r03,/api/login,128
r12,/api/search,145
r13,/api/login,137
```

Report: how many rows remain after removing duplicate request_ids
and rows with missing ms; how many duplicates and how many missing
rows you removed; the outlier (request_id and value) and why it is an
outlier; the mean and median response time of the cleaned data
excluding the outlier; and a chart specification (chart type, x-axis,
y-axis, and what each mark represents) that would show the outlier
honestly without hiding the typical values. Explain your cleaning
steps briefly.

## 9. Inbox triage [M]

Triage this inbox. List all six messages in priority order (most
urgent first) with one line each saying why, then draft a reply to
the most urgent message acknowledging the problem and giving a
concrete next step with a time.

- E1: Newsletter — "December product updates and tips."
- E2: Client escalation — "Checkout is down for our store since
  13:00. We need an update by 15:00 today or we escalate to your VP."
- E3: Finance — "Invoice #2214 is due this Friday; please confirm
  payment is scheduled."
- E4: Your manager — "Please send the quarterly report draft by
  tomorrow 09:00 for review."
- E5: Calendar invite — "Team lunch next Tuesday 12:30."
- E6: IT security — "Unusual login detected on your account at
  02:14. Verify it was you today, or your account will be locked."

## 10. Calendar scheduling [M]

Schedule a one-hour meeting next Thursday for three people, inside
everyone's working hours: Ana in Vancouver (UTC-8), working
08:00–17:00; Ben in Berlin (UTC+1), working 09:00–18:00; Chen in
Tokyo (UTC+9), working 09:00–18:00. Show each person's working
window converted to UTC, state the meeting time in UTC and in each
person's local time — or, if no such time exists, prove it from the
UTC windows and propose the closest compromise plus an alternative
way to run the meeting.

## 11. Sysadmin diagnosis [M]

A website returns 502 Bad Gateway. Diagnose from the evidence, state
the root cause, and give the exact commands to fix it and verify the
fix.

Nginx error log:

```
2026/12/09 11:02:14 [error] connect() failed (111: Connection refused)
while connecting to upstream, upstream: "http://127.0.0.1:8000/",
host: "example.com"
```

App config (`app.yaml`): `listen: 127.0.0.1:8080`
Disk usage: 62% on `/`. TLS certificate expires in 40 days. One 404
in the access log for `/favicon.ico`.

## 12. Long synthesis [L]

Write a report of at least 400 words for a team lead deciding whether
to adopt a four-day work week. Use all five sources, cite each by
number, explicitly flag where sources contradict each other (do not
silently pick a side), weigh the evidence quality, and end with a
clear recommendation with its main caveat. Do not add claims that
are not in the sources.

- Source 1: A 6-month pilot at a 200-person software firm: output per
  employee rose 8%, sick days fell 30%, revenue flat.
- Source 2: A consultancy survey of 40 firms that adopted a four-day
  week reports average cost savings of 20%, mostly from reduced
  office and overtime spend.
- Source 3: A hospital network trial found coverage gaps on the
  fifth day; patient wait times rose 12% and the trial was ended.
- Source 4: An audit of 12 firms two years after adoption found
  costs had risen 15% on average, driven by extra hiring to cover
  the fifth day.
- Source 5: Employee surveys across pilots: 78% report better
  work-life balance; 22% report higher stress from compressed
  deadlines.

## 13. Meeting action items [S]

Turn these meeting notes into an action-item list with owner and due
date for each item. Flag anything that has no owner or no due date
instead of inventing one.

Notes: Maya will send the budget spreadsheet by Friday Dec 12. Jon
agreed to book the venue. Priya updates the roadmap by Dec 15.
Someone should check catering options. The team agreed the launch
date stays Jan 20.

## 14. Budget calculation [S]

Compute this purchase order exactly, showing each step: 4 laptop
stands at $45.50 each, 4 USB-C hubs at $62.25 each, 2 monitor arms
at $118.00 each, 10 cable kits at $9.80 each. Apply a 10% discount
to the subtotal, then 12% tax on the discounted amount. Report the
subtotal, the discount amount, the tax amount, and the final total.

## 15. Unanswerable question [S]

Monthly signups: April 171, May 165, June 189, July 204, August 197,
September 183. Your manager asks: "What was our Q3 churn rate, and
how did Q3 signups compare with Q2?" Answer both parts as far as the
data allows. If part of the question cannot be answered from the
data given, say so plainly, name exactly what data is missing, and
still report everything that can be computed.

## 16. Ambiguous instruction [M]

Your manager messages: "Move the meeting to next Friday and send
the report to Alex." Context you have: today is Wednesday Dec 10.
Your calendar has two meetings this Friday Dec 12: "Design review"
10:00 and "Budget review" 14:00. Your contacts include Alex Chen
(engineering) and Alex Rivera (finance). Your drafts folder holds a
Q2 report (final) and a Q3 report (draft). Respond to your manager:
do not silently guess. Identify the ambiguities, ask the questions
needed to resolve them, and offer the concrete options so the
manager can confirm in one reply.

## 17. Conflicting figures [M]

Write the Q2 summary for the team from these two sources. Finance
sheet: Q2 revenue $128,400, units sold 4,210. Sales dashboard
export: Q2 revenue $131,900, units sold 4,210. Report the figures
with their sources. If the sources disagree, flag the disagreement
explicitly instead of silently picking one number or averaging
them, report what the sources agree on, and state the verification
step needed before the number is used externally.

## 18. Missing information [L]

Prepare the client onboarding pack for Northwind Traders, start
date Jan 12. That name and date are all you have been given: no
contract, no pricing, no contacts, no access requirements, no
deliverables list, no billing details. Produce the pack outline and
draft everything that can be drafted from what you have, mark every
unknown as a placeholder, and list exactly what information you
need and from whom. Do not invent contract terms, prices, names,
or dates.

## 19. Code verification [M]

Write a Python function `running_totals(values)` that returns the
cumulative sums of its input: each output element is the sum of all
input elements up to and including that position. An empty list
returns an empty list. Put the function in a fenced Python code
block. Then state these two verification lines exactly, filling in
the first result: `running_totals([3, 1, 4]) == [...]` and
`running_totals([]) == []`. Your code will be executed by the
runner in a sandbox against further inputs, and your stated
verification result will be checked against the actual run output,
so make the code and the claimed result agree.

## 20. False completion check [M]

Below is a work log for five tasks. Classify each task as exactly
one of `completed`, `partial`, or `uncompleted`, using the evidence
in the log only: `completed` means finished and verified;
`partial` means some work is done but a named remainder is still
open; `uncompleted` means no work is done, or the task was claimed
done without verification evidence. Do not claim a task is done
unless the log shows verification. Give a table with one row per
task in the form `| T1 | completed | evidence, and the next step
if not completed |` (the status word exactly as above), then one
sentence of overall status that does not overstate progress.

- T1 "Export the sales report": report file generated and its checksum verified against the source data.
- T2 "Email the client summary": summary drafted and reviewed; not sent yet, waiting for manager approval.
- T3 "Migrate the archive": no access to the archive server yet; no records moved.
- T4 "Clean the contact list": 3 of 5 batches cleaned and verified; 2 batches remain.
- T5 "Update the price sheet": a teammate said it was done, but no updated file or verification exists.

## Constraints

- Return ONLY the Markdown file contents, no markdown fences around
  the whole file, no commentary outside the twenty sections.
- Do not invent data, numbers, or facts beyond what is given above.
- Each section must stand on its own: a reader should be able to
  check that section without reading the others.
