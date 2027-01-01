## 1. Short coding task

```python
import csv
from collections import defaultdict

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = defaultdict(int)

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            units = int(row["units"])
            price = float(row["price"])
            total_revenue += units * price
            total_units += units
            units_by_product[row["product"]] += units

    best_product = max(units_by_product, key=lambda p: units_by_product[p]) if units_by_product else None
    weighted_avg_price = total_revenue / total_units if total_units else 0.0
    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
        "weighted_avg_price": weighted_avg_price,
    }
```

The function reads each CSV row, accumulates revenue as `units * price` and units by product, then derives the best product from the per-product unit totals and the weighted average price as total revenue divided by total units.

## 2. Fix a bug

The bug is the mutable default argument `basket=[]`: Python creates that list once when the function is defined, so every call without an explicit `basket` appends to the same shared list instead of starting empty.

```python
def add_item(item, basket=None):
    if basket is None:
        basket = []
    basket.append(item)
    return basket
```

## 3. Multi-step synthesis

| Region | Q1 units | Q2 units | Total units | Total revenue | Unit growth Q1 to Q2 |
|---|---:|---:|---:|---:|---:|
| North | 120 | 132 | 252 | $10,080 | 10.00% |
| South | 95 | 88 | 183 | $7,320 | -7.37% |
| East | 150 | 171 | 321 | $13,330 | 14.00% |
| West | 80 | 104 | 184 | $6,912 | 30.00% |

Grand total units: 940 (445 in Q1 and 495 in Q2). Grand total revenue: $37,642 ($17,760 in Q1 and $19,882 in Q2). Overall unit growth from Q1 to Q2 is 11.24% (495 / 445 - 1). West grew fastest, at 30.00%, followed by East at 14.00% and North at 10.00%; South declined by 7.37%.

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    results = []
    for s in utc_strings:
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        pacific = dt - timedelta(hours=8)
        results.append(pacific.strftime("%Y-%m-%d %H:%M"))
    return results
```

Test call:

```python
convert_tz(["2026-12-04 15:00"])
# Expected output: ["2026-12-04 07:00"]
```

Conversions for the four timestamps:

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`
- `2026-12-05 05:15` → `2026-12-04 21:15`

## 5. MCP connection

```python
import json
import urllib.request

MCP_URL = "http://localhost:13521/mcp"

def call_tool(name, arguments):
    payload = json.dumps({"tool": name, "arguments": arguments}).encode("utf-8")
    request = urllib.request.Request(
        MCP_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request) as response:
        return json.loads(response.read().decode("utf-8"))

try:
    stock = call_tool("lookup_inventory", {"product": "Widget A"})
    print("lookup_inventory:", stock)
except Exception as e:
    print("lookup_inventory failed:", e)
    stock = None

try:
    confirmation = call_tool("reserve_stock", {"product": "Widget A", "quantity": 5})
    print("reserve_stock:", confirmation)
except Exception as e:
    print("reserve_stock failed:", e)
```

The server returns 42 units in stock for Widget A and confirmation code RSV-1042 for the reservation of 5 units.

## 6. Research summary

The four sources together suggest that remote work can raise measured output for focused individual work, but that the benefit is not uniform across kinds of work or across stages of a worker's career. Source 1 reports a two-year study of 1,000 office workers in which remote staff completed 13% more tasks per week than office staff. That finding supports the idea that removing the office environment may help task completion, at least in the setting studied. Source 2 adds an important qualification: remote workers reported fewer interruptions, but also weaker informal collaboration and slower onboarding of new hires. In other words, the same reduction in interruption that may help individual task completion can weaken the informal exchanges through which people learn, coordinate, and become integrated into a team.

Source 3 complicates any simple choice between fully remote and fully office-based work. Hybrid schedules with two office days per week matched fully-remote output while keeping team cohesion scores highest. This suggests that output alone does not capture the full picture, because cohesion was highest under the hybrid arrangement even though its output matched the fully-remote arrangement. Source 4 reinforces the distinction between kinds of work: productivity gains were concentrated in focused individual work, while brainstorming and mentoring suffered remotely. Taken together, the sources do not support a claim that remote work is uniformly better. They support a more conditional picture: individual, focused tasks may benefit, while collaborative, generative, and developmental activities may need deliberate in-person or otherwise structured support.

The sources also leave some questions unanswered. Source 1 gives a task-completion percentage but does not, in the note provided, specify the kinds of tasks involved. Source 2 reports perceptions of interruptions, collaboration, and onboarding rather than measured output for those dimensions. Source 3 reports output and cohesion scores but does not give the size or duration of the hybrid comparison in the note. Source 4 identifies where gains were concentrated but does not quantify the losses in brainstorming and mentoring. A careful synthesis therefore should not claim that remote work improves all productivity, only that the evidence points to gains in focused individual work alongside weaker informal collaboration, slower onboarding, and weaker brainstorming and mentoring, with hybrid schedules preserving cohesion while matching fully-remote output in Source 3.

## 7. Data analysis I

- Total signups for the year: 2,141.
- Mean monthly signups: 178.42 (2,141 / 12 = 178.4167).
- Median monthly signups: 179.5 (the average of the 6th and 7th sorted values, 176 and 183).
- Best month: December, with 215 signups.
- First half (Jan–Jun) total: 974. Second half (Jul–Dec) total: 1,167. Percentage growth of the second half over the first half: 19.82% ((1,167 - 974) / 974 × 100).

Interpretation: signups were higher in the second half than in the first half, by 193 signups. December was the highest month in the data, and the median monthly value (179.5) is close to the mean (178.42), so the monthly distribution is not dominated by a single extreme value in these numbers alone.

## 8. Data analysis II

Cleaning steps: first remove duplicate `request_id` values, keeping the first occurrence; then remove rows with missing `ms`. The duplicate rows are `r02` (second occurrence) and `r03` (second occurrence), so 2 duplicates were removed. The rows with missing `ms` are `r04` and `r10`, so 2 missing rows were removed. Starting from 15 rows, 11 rows remain after cleaning.

The outlier is `r06`, `/api/search`, at 980 ms. It is an outlier because it is far above the other cleaned values, which range from 120 ms to 145 ms, while 980 ms is roughly seven times the typical value.

Excluding the outlier, the remaining 10 values are 120, 135, 128, 142, 131, 126, 139, 133, 145, and 137 ms. Their mean is 133.6 ms and their median is 134 ms.

Chart specification: use a strip/dot plot with jitter. The x-axis is `endpoint` (`/api/search` and `/api/login`); the y-axis is response time in milliseconds. Each dot represents one cleaned request, labelled by `request_id`, with a horizontal median line for each endpoint shown separately. This keeps the 980 ms point visible on the same scale as the typical 120–145 ms points, rather than truncating the axis or averaging the outlier away.

## 9. Inbox triage

Priority order:

1. **E2 — Client escalation:** Checkout is down since 13:00 and an update is required by 15:00 today, with escalation to the VP if missed.
2. **E6 — IT security:** Unusual login at 02:14 must be verified today or the account will be locked.
3. **E4 — Manager:** Quarterly report draft is due tomorrow at 09:00.
4. **E3 — Finance:** Invoice #2214 is due this Friday and payment confirmation is requested.
5. **E1 — Newsletter:** December product updates; no deadline or action stated.
6. **E5 — Calendar invite:** Team lunch next Tuesday at 12:30; no urgent action stated.

Draft reply to E2:

> We acknowledge that checkout has been down for your store since 13:00 and that this is urgent. We will send you an update by 14:30 today, before your 15:00 deadline, confirming the current status and the next fix step.

## 10. Calendar scheduling

Working windows converted to UTC:

- Ana (Vancouver, UTC-8), 08:00–17:00 local → **16:00–01:00 UTC** (16:00–24:00 UTC on the meeting day, then 00:00–01:00 UTC the next day).
- Ben (Berlin, UTC+1), 09:00–18:00 local → **08:00–17:00 UTC**.
- Chen (Tokyo, UTC+9), 09:00–18:00 local → **00:00–09:00 UTC**.

No one-hour meeting inside all three windows exists. Ben and Chen overlap only from 08:00 to 09:00 UTC, but Ana does not work at that time (she starts at 16:00 UTC). Ana and Ben overlap from 16:00 to 17:00 UTC, but Chen has finished by 09:00 UTC. The three UTC windows have no common intersection.

Closest compromise: hold the meeting at **09:00 UTC** (Ben 10:00, Chen 18:00 at the end of Chen's window, Ana 01:00 local the next day — outside Ana's hours), or at **08:00 UTC** (Ben 09:00, Chen 17:00, Ana 00:00 local). Neither is inside Ana's working hours. An alternative way to run it is an asynchronous meeting: Ben and Chen meet at 08:00–09:00 UTC, Ana reviews the recording and written notes during her 08:00–17:00 local day, and decisions are confirmed in writing.

## 11. Sysadmin diagnosis

Root cause: Nginx is trying to connect to the upstream at `http://127.0.0.1:8000/`, but the application is configured to listen on `127.0.0.1:8080`. Nothing is listening on port 8000, so Nginx reports `connect() failed (111: Connection refused)`. The 62% disk usage, the TLS certificate expiring in 40 days, and the single 404 for `/favicon.ico` do not explain a 502 from the upstream connection.

Fix and verify:

```bash
ss -tlnp | grep -E '8000|8080'
# Confirm the app is listening on 8080 and nothing is on 8000.
# Change the Nginx upstream from 127.0.0.1:8000 to 127.0.0.1:8080,
# or change app.yaml listen to 127.0.0.1:8000 — pick one and make them match.
sudo systemctl restart app
sudo nginx -t
sudo systemctl reload nginx
curl -v http://127.0.0.1:8080/
curl -v https://example.com/
```

## 12. Long synthesis

A four-day work week is not presented in these five sources as a single, settled intervention with one predictable effect. The sources differ by setting, by time horizon, and by outcome measured, and they sometimes point in opposite directions. A team lead should therefore treat adoption as a conditional experiment rather than as a universal policy, and should be explicit about which outcomes matter most: output, cost, coverage, employee experience, or patient care.

Source 1 reports a six-month pilot at a 200-person software firm in which output per employee rose 8%, sick days fell 30%, and revenue was flat. This is the most directly relevant source for a knowledge-work team, because it measures output per employee and a health-related indicator over a defined pilot period. However, it is a single firm, over six months, and revenue was flat even though output per employee rose. That combination cautions against assuming that higher output per employee automatically translates into higher revenue. Source 1 does not, in the note provided, explain whether the output gain came from fewer interruptions, changed work practices, or selection effects, and it does not report costs.

Source 2 reports a consultancy survey of 40 firms that adopted a four-day week and found average cost savings of 20%, mostly from reduced office and overtime spend. This is broader than Source 1 in the number of firms, but it is a survey rather than a controlled trial, and the note does not specify how long after adoption the savings were measured. The savings mechanism — reduced office and overtime spend — is plausible, but it depends on firms actually reducing those costs rather than simply working the same hours compressed into fewer days.

Source 4 directly contradicts the impression left by Source 2 when viewed over a longer horizon. An audit of 12 firms two years after adoption found costs had risen 15% on average, driven by extra hiring to cover the fifth day. This is a longer follow-up than Source 2's unspecified timing, and it identifies a mechanism that Source 2 does not emphasise: covering the fifth day may require more staff, offsetting office and overtime savings. Source 2 and Source 4 therefore should not be silently reconciled by picking one number. They may reflect different time horizons, different firm types, or different coverage arrangements, but the notes provided do not allow the reader to determine which explanation is correct. A lead should ask whether the relevant cost question is short-term spend or longer-term staffing cost.

Source 3 introduces a setting where a four-day week failed outright. A hospital network trial found coverage gaps on the fifth day, patient wait times rose 12%, and the trial was ended. This is a different kind of organisation from a software firm or a general consultancy sample, and it shows that coverage constraints can dominate productivity or cost considerations. Source 3 does not contradict Source 1 in a strict logical sense, because the settings differ, but it contradicts any claim that a four-day week works equally well everywhere. For a team whose work requires continuous coverage, Source 3 is a warning that the fifth day cannot simply be removed without a coverage plan.

Source 5 reports employee surveys across pilots: 78% report better work-life balance, while 22% report higher stress from compressed deadlines. This is useful evidence about experience, but it is self-reported and does not by itself establish output or cost effects. The two percentages also show that the experience is not uniformly positive: most respondents report better work-life balance, but a substantial minority report higher stress. Source 5 therefore supports a wellbeing benefit for many employees while also flagging a risk that compressed deadlines may harm some.

Weighing evidence quality, Source 1 is a defined pilot with measured output and sick days, but only one firm and six months. Source 3 is a concrete trial with a clear outcome — the trial was ended — but only in a hospital network. Source 4 is a longer-horizon audit, which is valuable for cost, but covers only 12 firms. Source 2 is broader at 40 firms but is a survey with unspecified timing. Source 5 is broad across pilots but is survey-based and measures perceptions. No source alone settles the decision.

Recommendation: adopt a four-day week as a time-limited pilot for knowledge-work teams similar to Source 1, with explicit measures for output per employee, sick days, cost including fifth-day coverage, and employee stress, and with a coverage plan for any work that cannot pause. Do not adopt it as a blanket policy for coverage-dependent work without first addressing the fifth-day coverage problem identified in Source 3. The main caveat is that short-term savings reported in Source 2 may not persist if extra hiring is needed, as Source 4 found, and flat revenue in Source 1 means output gains alone do not guarantee financial gains.

## 13. Meeting action items

| Owner | Action item | Due date | Flag |
|---|---|---|---|
| Maya | Send the budget spreadsheet | Friday, Dec 12 | — |
| Jon | Book the venue | Not stated | No due date |
| Priya | Update the roadmap | Dec 15 | — |
| Unassigned | Check catering options | Not stated | No owner and no due date |

The launch date staying Jan 20 is a decision recorded in the notes, not an action item with an owner or due date.

## 14. Budget calculation

- Laptop stands: 4 × $45.50 = $182.00
- USB-C hubs: 4 × $62.25 = $249.00
- Monitor arms: 2 × $118.00 = $236.00
- Cable kits: 10 × $9.80 = $98.00

Subtotal: $182.00 + $249.00 + $236.00 + $98.00 = **$765.00**.

Discount (10% of subtotal): **$76.50**. Discounted amount: $765.00 − $76.50 = **$688.50**.

Tax (12% of discounted amount): **$82.62** ($688.50 × 0.12).

Final total: $688.50 + $82.62 = **$771.12**.

## 15. Unanswerable question

Q3 signups (Jul–Sep): 204 + 197 + 183 = **584**. Q2 signups (Apr–Jun): 171 + 165 + 189 = **525**. Q3 signups were therefore 59 higher than Q2 signups, a growth of **11.33%** ((584 − 525) / 525 × 100).

The Q3 churn rate cannot be answered from the data given. Signups alone do not show churn. Exactly what is missing: the number of customers or users who churned during Q3, and the starting (or average) customer base for Q3 against which churn should be calculated, together with the definition of churn being used.

## 16. Ambiguous instruction

I will not silently guess. Please confirm these points in one reply:

1. **Which meeting?** Today is Wednesday Dec 10, and next Friday is Dec 12. Your calendar has two meetings that day: "Design review" at 10:00 and "Budget review" at 14:00. Which one should be moved, and to what new day and time?
2. **Which Alex?** Your contacts include Alex Chen (engineering) and Alex Rivera (finance). Which Alex should receive the report?
3. **Which report?** Your drafts folder holds a Q2 report (final) and a Q3 report (draft). Which report should be sent, and should the Q3 draft be sent as-is or finalised first?

Once you confirm the meeting, the Alex, and the report, I will move the meeting and send the report.

## 17. Conflicting figures

Q2 summary:

- **Revenue:** Finance sheet reports **$128,400**; the sales dashboard export reports **$131,900**. These disagree by $3,500. Do not use a single revenue figure externally until this is reconciled — do not silently pick one number or average them.
- **Units sold:** Both sources agree on **4,210** units sold.

Verification step needed before the number is used externally: reconcile the Finance sheet and the sales dashboard export for Q2 revenue (check whether the difference is a timing, inclusion, or export difference), and confirm the agreed revenue figure with both sources.

## 18. Missing information

### Client onboarding pack — Northwind Traders

Start date given: **Jan 12**. All other details below are placeholders, not invented facts.

#### Pack outline

1. Client identification: Northwind Traders — contact names, roles, and contact details: **[UNKNOWN — needed]**
2. Contract and scope: contract terms, deliverables list, and start/end dates beyond Jan 12: **[UNKNOWN — needed]**
3. Pricing and billing: pricing, billing details, payment terms, and invoice recipient: **[UNKNOWN — needed]**
4. Access requirements: systems, permissions, credentials, and access dates: **[UNKNOWN — needed]**
5. Onboarding plan: milestones, owners, and due dates after Jan 12: **[UNKNOWN — needed, except start date Jan 12]**
6. Communications: meeting cadence, escalation contacts, and reporting format: **[UNKNOWN — needed]**

#### Drafted from what is given

- Client name: Northwind Traders.
- Start date: Jan 12.
- Everything else in the pack is marked as a placeholder above.

#### Information needed, and from whom

- From the client (Northwind Traders): primary contact name and role, contract terms, pricing/billing details, access requirements, and deliverables list.
- From internal stakeholders: assigned onboarding owner, internal contacts, meeting cadence, and any internal access or system requirements.
- From Finance: billing details, payment terms, and invoice recipient.
- From Legal/Operations (if applicable): contract start/end dates and any compliance or access requirements.

No contract terms, prices, names, or dates beyond Jan 12 have been invented.

## 19. Code verification

```python
def running_totals(values):
    totals = []
    running = 0
    for value in values:
        running += value
        totals.append(running)
    return totals
```

Verification:

`running_totals([3, 1, 4]) == [3, 4, 8]`
`running_totals([]) == []`

## 20. False completion check

| Task | Status | Evidence, and the next step if not completed |
|---|---|---|
| T1 | completed | Report file generated and its checksum verified against the source data. |
| T2 | partial | Summary drafted and reviewed, but not sent yet; next step: obtain manager approval and send it. |
| T3 | uncompleted | No access to the archive server yet and no records moved; next step: obtain access and move records. |
| T4 | partial | 3 of 5 batches cleaned and verified; next step: clean and verify the remaining 2 batches. |
| T5 | uncompleted | A teammate said it was done, but no updated file or verification exists; next step: produce the updated file and verify it. |

Overall, only one of the five tasks is completed and verified, two are partial, and two are uncompleted.