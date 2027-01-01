## 1. Short coding task

```python
import csv

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    units_by_product = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            units = int(row["units"])
            price = float(row["price"])
            total_units += units
            total_revenue += units * price
            units_by_product[row["product"]] = units_by_product.get(row["product"], 0) + units
    best_product = max(units_by_product, key=units_by_product.get)
    weighted_avg_price = total_revenue / total_units
    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
        "weighted_avg_price": weighted_avg_price,
    }
```

The function streams the CSV row by row, accumulating `units * price` into `total_revenue` and `units` into `total_units`, while tallying units per product in a dictionary. It then picks the product with the highest unit tally as `best_product` and divides total revenue by total units for the weighted average price.

## 2. Fix a bug

The bug is the mutable default argument `basket=[]`: the default list is created once when the function is defined, so every call without an explicit basket appends to the same shared list, leaking items between calls. The fix is the standard `None` sentinel — create a fresh list inside the function when no basket is passed.

```python
def add_item(item, basket=None):
    if basket is None:
        basket = []
    basket.append(item)
    return basket
```

## 3. Multi-step synthesis

| Region | Q1 units | Q2 units | Total units | Total revenue | Unit growth Q1→Q2 |
|--------|----------|----------|-------------|---------------|-------------------|
| North | 120 | 132 | 252 | $10,080 | +10.0% |
| South | 95 | 88 | 183 | $7,320 | −7.37% |
| East | 150 | 171 | 321 | $13,330 | +14.0% |
| West | 80 | 104 | 184 | $6,912 | +30.0% |
| **All** | **445** | **495** | **940** | **$37,642** | **+11.24%** |

**Summary.** Grand total units across all four regions: **940**. Grand total revenue: **$37,642**. Overall unit growth from Q1 (445 units) to Q2 (495 units): (495 − 445) / 445 = **+11.24%**. The fastest-growing region was **West, at +30.0%** (80 → 104 units).

## 4. Build a tool

```python
from datetime import datetime, timedelta

def convert_tz(utc_strings):
    """Convert 'YYYY-MM-DD HH:MM' UTC strings to Pacific Time (UTC-8)."""
    out = []
    for s in utc_strings:
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M") - timedelta(hours=8)
        out.append(dt.strftime("%Y-%m-%d %H:%M"))
    return out
```

Test call:

```python
convert_tz(["2026-12-04 07:30"])
# Expected output: ["2026-12-03 23:30"]   (rolls back one day)
```

Converted timestamps (UTC → Pacific, UTC−8):

- `2026-12-04 15:00` → `2026-12-04 07:00`
- `2026-12-04 18:30` → `2026-12-04 10:30`
- `2026-12-04 22:00` → `2026-12-04 14:00`
- `2026-12-05 05:15` → `2026-12-04 21:15` (date rolls back a day)

## 5. MCP connection

```python
import json
import urllib.request

MCP_URL = "http://localhost:13521/mcp"

def rpc(payload):
    """Send one JSON-RPC 2.0 request to the MCP server and return the 'result' field."""
    req = urllib.request.Request(
        MCP_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        body = json.loads(resp.read())
    if "error" in body:
        raise RuntimeError(f"MCP error: {body['error']}")
    return body["result"]

def call_tool(name, arguments):
    result = rpc({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    })
    # MCP tool results carry content blocks; join any text content.
    if isinstance(result, dict) and "content" in result:
        return "".join(c.get("text", "") for c in result["content"] if c.get("type") == "text")
    return result

try:
    stock = call_tool("lookup_inventory", {"product": "Widget A"})
    print(f"Stock for Widget A: {stock}")
except Exception as e:
    print(f"lookup_inventory failed: {e}")
    stock = None

try:
    confirmation = call_tool("reserve_stock", {"product": "Widget A", "quantity": 5})
    print(f"Reservation result: {confirmation}")
except Exception as e:
    print(f"reserve_stock failed: {e}")
    confirmation = None
```

Outcome: the server returns **42 units in stock** for Widget A and confirmation code **RSV-1042** for the reservation of 5 units.

## 6. Research summary

The four sources taken together present a largely positive picture of remote work's effect on productivity, with important trade-offs. Source 1 reports quantitative gains: a two-year study of 1,000 office workers found that remote staff completed 13% more tasks per week than office staff. Source 2 explains part of the mechanism behind such gains — remote workers reported fewer interruptions — but also identifies costs: weaker informal collaboration and slower onboarding of new hires. Source 4 narrows where the gains come from: productivity gains were concentrated in focused individual work, while brainstorming and mentoring suffered remotely. This is consistent with Source 2's finding on weakened informal collaboration.

Source 3 offers a middle path: hybrid schedules of two office days per week matched fully-remote output while keeping team cohesion scores highest. Read together, Sources 1 and 4 suggest that output rises mainly through protected individual focus time, while Sources 2 and 4 show that the losses cluster in collaborative and mentoring activities — which is exactly the kind of work a hybrid schedule (Source 3) appears to preserve. The evidence base differs in kind: Source 1 is a two-year study of 1,000 workers, whereas Sources 2, 3, and 4 are characterised only as reported findings (self-reported experience, schedule comparisons, and concentration of gains, respectively). No source addresses long-term effects beyond the two-year window, and none compares remote work to office work on dimensions other than the tasks, interruptions, collaboration, onboarding, cohesion, brainstorming, and mentoring described here.

## 7. Data analysis I

Data (Jan–Dec 2026): 142, 158, 149, 171, 165, 189, 204, 197, 183, 176, 192, 215.

- **Total signups:** 142 + 158 + 149 + 171 + 165 + 189 + 204 + 197 + 183 + 176 + 192 + 215 = **2,141**
- **Mean monthly signups:** 2,141 / 12 = **178.42** (178.4166…)
- **Median monthly signups:** sorted values are 142, 149, 158, 165, 171, 176, 183, 189, 192, 197, 204, 215; with 12 values the median is the mean of the 6th and 7th: (176 + 183) / 2 = **179.5**
- **Best month:** **December, 215 signups**
- **Half-year growth:** Jan–Jun = 142 + 158 + 149 + 171 + 165 + 189 = 974; Jul–Dec = 204 + 197 + 183 + 176 + 192 + 215 = 1,167. Growth = (1,167 − 974) / 974 = 193 / 974 = **+19.82%** (19.8152%)

Interpretation: signups trended upward over the year, with the second half 19.82% above the first half and the peak in December; the mean (178.42) sits below the median (179.5), indicating a few weak early months (April–June included 149, 165) pull the average down while later months run consistently higher.

## 8. Data analysis II

**Cleaning steps.** (1) Remove exact duplicate request_ids, keeping the first occurrence: `r02` (135 ms, appears twice) and `r03` (128 ms, appears twice) — that is **2 duplicate rows removed**. (2) Remove rows with a blank `ms` value: `r04` and `r10` — that is **2 missing rows removed**. The raw file had 15 rows.

**Rows remaining: 11** (r01, r02, r03, r05, r06, r07, r08, r09, r11, r12, r13).

**Outlier:** `r06`, `/api/search`, **980 ms**. Every other cleaned value lies between 120 and 145 ms; r06 is roughly 6.8× the next-highest value (145 ms), so it is far separated from the rest of the distribution.

**Cleaned data excluding the outlier** (10 values: 120, 126, 128, 131, 133, 135, 137, 139, 142, 145):

- **Mean:** 1,336 / 10 = **133.6 ms**
- **Median:** (133 + 135) / 2 = **134 ms**

**Chart specification.** Box-and-whisker plot (Tukey style), one box per endpoint (`/api/search`, `/api/login`):

- **Chart type:** box plot with individual outlier points drawn.
- **X-axis:** endpoint.
- **Y-axis:** response time in milliseconds.
- **Each mark:** one request; the box spans the interquartile range with a line at the median, whiskers extend to the most extreme non-outlier values, and any point beyond the whiskers (here r06 at 980 ms) is plotted as its own labelled dot rather than clipped or absorbed into the whisker.

This shows the outlier honestly as a distinct mark while the box and whiskers preserve the typical 120–145 ms range; on a linear axis r06 will sit far above the boxes, which is the truthful representation.

## 9. Inbox triage

Priority order (most urgent first):

1. **E2 — Client escalation.** Checkout down since 13:00 with a hard deadline of 15:00 today before escalation to the VP; direct revenue impact.
2. **E6 — IT security.** Unusual login at 02:14 must be verified today or the account gets locked — a same-day deadline with a blocking consequence.
3. **E4 — Manager.** Quarterly report draft due tomorrow 09:00; earliest fixed deadline after today.
4. **E3 — Finance.** Invoice #2214 due this Friday; needs a confirmation reply, but the deadline is later in the week.
5. **E5 — Calendar invite.** Team lunch Tuesday 12:30; only needs an RSVP.
6. **E1 — Newsletter.** No action required; read or archive.

Draft reply to E2 (most urgent):

> Subject: Re: Checkout down — status and next update
>
> Hi, thanks for flagging this. Sorry that checkout has been down for your store since 13:00 — I understand the impact and the 15:00 deadline.
>
> Next step: I have escalated this to our on-call engineer just now, and we are reproducing the failure against your store's checkout flow. I will send you a concrete status update — current diagnosis and estimated fix time — by 15:00 today as requested, and a further update every 30 minutes until checkout is restored.
>
> I will confirm here as soon as the fix is deployed and verified.
>
> Best regards

## 10. Calendar scheduling

Convert each working window to UTC (local = UTC + offset):

- **Ana (Vancouver, UTC−8):** 08:00–17:00 local → **16:00–01:00 UTC**
- **Ben (Berlin, UTC+1):** 09:00–18:00 local → **08:00–17:00 UTC**
- **Chen (Tokyo, UTC+9):** 09:00–18:00 local → **00:00–09:00 UTC**

**Intersection:** Ana ∩ Ben = 16:00–17:00 UTC. Intersecting that with Chen's 00:00–09:00 UTC gives the empty set. **No one-hour meeting fits inside all three working windows.**

Proof from the UTC windows: the only overlap between Ana (16:00–01:00) and Chen (00:00–09:00) is 00:00–01:00 UTC; Ben's window (08:00–17:00 UTC) does not include any of 00:00–01:00, so no hour exists that is inside all three.

**Closest compromise:** 08:00–09:00 UTC next Thursday — Ben 09:00–10:00 (within hours), Chen 17:00–18:00 (within hours), Ana 00:00–01:00 (well outside her day). This maximises in-hours attendance at 2 of 3.

**Alternative:** run the meeting asynchronously — share a short agenda and decision doc beforehand, have each person leave comments within their own working hours, and hold a 15-minute follow-up only for the items that need live discussion.

## 11. Sysadmin diagnosis

**Evidence.** Nginx logs `connect() failed (111: Connection refused) while connecting to upstream "http://127.0.0.1:8000/"` — Nginx is proxying to port 8000, but nothing is listening there. The app config `app.yaml` says `listen: 127.0.0.1:8080` — the app listens on port 8080. Disk at 62% is healthy; the TLS certificate (40 days to expiry) is not the cause of a 502; the single `/favicon.ico` 404 is cosmetic.

**Root cause:** a port mismatch — Nginx proxies to 127.0.0.1:8000 while the application listens on 127.0.0.1:8080, so connections are refused and Nginx returns 502.

**Commands to fix and verify:**

```bash
# 1. Confirm what is listening (expect the app on 8080, nothing on 8000)
sudo ss -ltnp | grep -E ':(8000|8080)\b'

# 2. Point Nginx upstream at the app's actual port (adjust the path to your vhost file)
sudo sed -i 's|127.0.0.1:8000|127.0.0.1:8080|g' /etc/nginx/sites-enabled/example.com

# 3. Validate and reload
sudo nginx -t && sudo systemctl reload nginx

# 4. Verify the fix
curl -sI http://127.0.0.1:8080/          # app responds directly
curl -sI https://example.com/            # expect HTTP 200, not 502
sudo tail -n 20 /var/log/nginx/error.log # no new "connection refused" entries
```

(Alternatively, change `app.yaml` to `listen: 127.0.0.1:8000` and restart the app — either side of the mismatch can be moved, but one must match the other.)

## 12. Long synthesis

**Recommendation memo: adopting a four-day work week**

The evidence on a four-day work week is genuinely mixed, and the contradictions between sources matter more than any single headline number.

**What the favourable evidence says.** Source 1 reports a six-month pilot at a 200-person software firm: output per employee rose 8%, sick days fell 30%, and revenue was flat. Source 2 reports a consultancy survey of 40 firms that adopted a four-day week, with average cost savings of 20%, mostly from reduced office and overtime spend. Source 5 reports employee surveys across pilots: 78% report better work-life balance, while 22% report higher stress from compressed deadlines.

**Where the sources contradict each other.** The cost picture is the sharpest contradiction. Source 2 claims average cost savings of 20%, mostly from reduced office and overtime spend, while Source 4 — an audit of 12 firms two years after adoption — found costs had risen 15% on average, driven by extra hiring to cover the fifth day. These cannot both be right as a general claim, and the disagreement is not resolved by the data given: Source 2 is a survey of 40 firms (self-reported, consultancy-run) while Source 4 is an audit of 12 firms (independently checked, longitudinal). I flag this rather than picking a side. The operational picture is also mixed: Source 1 shows flat revenue despite an 8% output rise, and Source 3 — a hospital network trial — found coverage gaps on the fifth day, patient wait times rose 12%, and the trial was ended. So output and wellbeing gains (Sources 1, 5) do not automatically translate into service coverage or revenue (Sources 1, 3).

**Evidence quality.** Source 1 is a single-firm pilot over six months — a real measurement but limited in scope and duration, and its revenue result (flat) undercuts a simple "productivity pays" reading. Source 2 is a survey of 40 firms, so its 20% savings figure is likely self-reported and may not survive audit. Source 4 is an audit of 12 firms at two years, which is the strongest evidence on the cost question precisely because it is longitudinal and audited, and it directly contradicts Source 2. Source 3 is a single-sector trial (hospital) that ended early — strong evidence for coverage-sensitive settings, weaker evidence for office-based work. Source 5 is survey data across pilots, showing a 78/22 split in employee experience, so the wellbeing benefit is common but not universal.

**Recommendation.** Adopt a four-day week as a time-boxed pilot rather than a permanent policy, with explicit coverage plans for the fifth day and a pre-committed review metric. The favourable evidence on output (Source 1) and employee experience (Source 5, 78%) is real, but the cost contradiction (Source 2's 20% savings vs Source 4's 15% cost rise after two years) and the coverage failure in Source 3 mean the financial case is not settled. **Main caveat:** the cost outcome is the open question — if the Source 4 pattern (extra hiring to cover the fifth day) repeats in your organisation, the savings claimed in Source 2 will not materialise, so the pilot must measure true all-in cost, not just office and overtime spend, before it is made permanent.

## 13. Meeting action items

| # | Action item | Owner | Due date |
|---|-------------|-------|----------|
| 1 | Send the budget spreadsheet | Maya | Friday, Dec 12 |
| 2 | Book the venue | Jon | **No due date given — needs to be set** |
| 3 | Update the roadmap | Priya | Dec 15 |
| 4 | Check catering options | **No owner given — needs an owner** | **No due date given — needs a due date** |

Flagged gaps: item 2 (Jon) has no due date; item 4 ("Someone should check catering options") has neither an owner nor a due date. Not inventing either.

Decision recorded (not an action item): the team agreed the launch date stays **Jan 20**.

## 14. Budget calculation

Line items:

- 4 laptop stands × $45.50 = $182.00
- 4 USB-C hubs × $62.25 = $249.00
- 2 monitor arms × $118.00 = $236.00
- 10 cable kits × $9.80 = $98.00

**Subtotal:** 182.00 + 249.00 + 236.00 + 98.00 = **$765.00**

**Discount (10% of subtotal):** 765.00 × 0.10 = **$76.50**

**Discounted amount:** 765.00 − 76.50 = $688.50

**Tax (12% of discounted amount):** 688.50 × 0.12 = **$82.62**

**Final total:** 688.50 + 82.62 = **$771.12**

## 15. Unanswerable question

Given data — monthly signups: April 171, May 165, June 189, July 204, August 197, September 183.

**Part 1 — Q3 churn rate: cannot be answered.** Churn rate requires churned (lost) customers or accounts, but the data given contains only signups. Missing: the number of customers/accounts lost (or churned) during Q3 (July–September), and ideally the starting customer count for Q3 to compute a rate. No churn figure can be derived from signups alone.

**Part 2 — Q3 signups vs Q2: answerable.**

- Q2 (April–June): 171 + 165 + 189 = **525**
- Q3 (July–September): 204 + 197 + 183 = **584**
- Change: 584 − 525 = +59; growth = 59 / 525 = **+11.24%** (11.2381%)

So Q3 signups were 584, up 11.24% over Q2's 525. The churn-rate half of the question remains unanswerable until churn data is supplied.

## 16. Ambiguous instruction

Manager's message: *"Move the meeting to next Friday and send the report to Alex."* Today is Wednesday Dec 10.

**Ambiguities identified:**

1. **"Next Friday"** — could mean this coming Friday (Dec 12) or the Friday of next week (Dec 19). Both readings are plausible.
2. **Which meeting** — two meetings exist this Friday Dec 12: "Design review" at 10:00 and "Budget review" at 14:00. The instruction does not say which one to move (or whether both).
3. **"Alex"** — two contacts match: Alex Chen (engineering) and Alex Rivera (finance).
4. **"The report"** — the drafts folder holds a Q2 report (final) and a Q3 report (draft); it is unclear which is meant.

**Questions for the manager (answerable in one reply):**

1. Do you mean **Friday Dec 12** (this Friday) or **Friday Dec 19** (next week's Friday)?
2. Which meeting should move — **Design review (10:00)** or **Budget review (14:00)** — or both?
3. Which Alex — **Alex Chen (engineering)** or **Alex Rivera (finance)**?
4. Which report — the **Q2 report (final)** or the **Q3 report (draft)**?

**Proposed defaults if you prefer to just confirm:** "Friday Dec 19; move Design review; send to Alex Chen; send the Q2 final report." One word-level confirmation on each point resolves everything.

## 17. Conflicting figures

**Q2 summary — figures as reported by each source:**

| Metric | Finance sheet | Sales dashboard export |
|--------|---------------|------------------------|
| Q2 revenue | $128,400 | $131,900 |
| Q2 units sold | 4,210 | 4,210 |

**Where the sources agree:** units sold — both report **4,210 units** for Q2.

**Where the sources disagree:** Q2 revenue. The finance sheet reports **$128,400**; the sales dashboard export reports **$131,900**. The gap is $3,500. I am flagging this disagreement explicitly rather than picking one number or averaging the two.

**Verification step needed before external use:** reconcile the two systems' revenue definitions — confirm whether the sales dashboard includes items the finance sheet excludes (e.g., pending vs settled revenue, tax treatment, or refunds), and identify which figure finance has signed off as the booked Q2 revenue. Until that reconciliation is done, cite the figure with its source ("$128,400 per the finance sheet" / "$131,900 per the sales dashboard") rather than stating a single number externally.

## 18. Missing information

**Client onboarding pack — Northwind Traders (start date: Jan 12).** Everything below marked `[PLACEHOLDER]` is unknown and must not be invented.

**1. Welcome / overview**
Draft: "Welcome, Northwind Traders! Your engagement start date is **Jan 12**." All other details — scope, objectives, success criteria — are `[PLACEHOLDER: contract/deliverables list]`.

**2. Key contacts**
`[PLACEHOLDER: client-side contacts and their roles]`; `[PLACEHOLDER: our side — account manager, delivery lead, escalation contact]`.

**3. Access and provisioning**
`[PLACEHOLDER: systems/accounts Northwind needs, requested access levels, provisioning owner, deadline relative to Jan 12]`.

**4. Deliverables and timeline**
`[PLACEHOLDER: deliverables list, milestones, and dates between Jan 12 and the end date]`.

**5. Pricing and billing**
`[PLACEHOLDER: pricing model, rates, invoicing schedule, billing contact, payment terms]`. Note: invoice #2214 in the inbox belongs to a different matter and is not evidence of Northwind's billing terms.

**6. Contract terms**
`[PLACEHOLDER: contract term, renewal, termination, and SLA terms]`.

**Information needed and from whom:**

| Needed | From whom |
|--------|-----------|
| Signed contract, scope, deliverables list | Account manager / sales |
| Pricing, payment terms, billing contact | Finance |
| Client contacts and points of contact | Account manager / Northwind |
| Access requirements and system list | Delivery/technical lead |
| Internal team assignments and escalation path | Delivery lead |

No contract terms, prices, names, or dates beyond "Northwind Traders" and "Jan 12" have been invented.

## 19. Code verification

```python
def running_totals(values):
    total = 0
    out = []
    for v in values:
        total += v
        out.append(total)
    return out
```

Each output element is the running sum of all input elements up to and including that position; an empty input produces an empty output because the loop never runs.

Verification lines:

`running_totals([3, 1, 4]) == [3, 4, 8]`

`running_totals([]) == []`

The claimed result `[3, 4, 8]` matches the code's actual output: 3 → 3, 3+1 → 4, 3+1+4 → 8.

## 20. False completion check

| Task | Status | Evidence and next step |
|------|--------|------------------------|
| T1 "Export the sales report" | completed | Report file generated and checksum verified against the source data — finished and verified. No next step. |
| T2 "Email the client summary" | partial | Summary drafted and reviewed, but not sent — waiting for manager approval. Next step: obtain manager approval and send. |
| T3 "Migrate the archive" | uncompleted | No access to the archive server yet; no records moved. Next step: obtain server access, then begin migration. |
| T4 "Clean the contact list" | partial | 3 of 5 batches cleaned and verified; 2 batches remain. Next step: clean and verify the remaining 2 batches. |
| T5 "Update the price sheet" | uncompleted | A teammate claimed it was done, but no updated file or verification exists — claimed without verification evidence. Next step: locate or produce the updated file and verify it. |

Overall status: of five tasks, one is completed and verified, two are partially done with named remainders, and two have no completed work — so progress is real but limited, and nothing beyond T1 can be reported as done.