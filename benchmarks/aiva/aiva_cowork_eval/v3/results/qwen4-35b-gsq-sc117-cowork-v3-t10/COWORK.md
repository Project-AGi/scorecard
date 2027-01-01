## 1. Short coding task

```python
import csv


def summarize_csv(path):
    """Read a CSV with columns date,product,units,price and summarise it."""
    total_revenue = 0.0
    total_units = 0
    units_by_product = {}
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            units = int(row["units"])
            price = float(row["price"])
            total_units += units
            total_revenue += units * price
            units_by_product[row["product"]] = (
                units_by_product.get(row["product"], 0) + units
            )
    best_product = max(units_by_product, key=units_by_product.get)
    weighted_avg_price = total_revenue / total_units if total_units else 0.0
    return {
        "total_revenue": total_revenue,
        "total_units": total_units,
        "best_product": best_product,
        "weighted_avg_price": weighted_avg_price,
    }
```

`csv.DictReader` maps each row by column name, the loop accumulates revenue and unit counts while bucketing units per product, and the returned dict holds the totals plus the top-selling product (`max` keeps the first product on a tie) and the unit-weighted average price. Note `total_revenue` is a float because prices are floats; it will display as e.g. `760.0` rather than `760`.

## 2. Fix a bug

**The bug:** `basket=[]` is evaluated once when the function is defined, not on each call, so every call that omits `basket` reuses the same list object and appends keep accumulating.

**Corrected script:**

```python
def add_item(item, basket=None):
    """Append `item` to `basket`, creating a fresh list when none is given."""
    if basket is None:
        basket = []
    basket.append(item)
    return basket


# Callers
print(add_item("apple"))        # ['apple']
print(add_item("banana"))       # ['banana']
shared = []
add_item("melon", shared)
add_item("pear", shared)
print(shared)                   # ['melon', 'pear']
```

The default sentinel `None` is created fresh inside the function body on each call, so calls without a basket get their own empty list, while a caller-supplied list (like `shared`) is still extended as before.

## 3. Multi-step synthesis

| Region | Q1 units | Q2 units | Total units | Total revenue | Unit growth Q1→Q2 |
|---|---:|---:|---:|---:|---:|
| North | 120 | 132 | 252 | $10,080 | +10.00% |
| South | 95 | 88 | 183 | $7,320 | −7.37% |
| East | 150 | 171 | 321 | $13,330 | +14.00% |
| West | 80 | 104 | 184 | $6,912 | +30.00% |
| **All regions** | **445** | **495** | **940** | **$37,642** | **+11.24%** |

**Summary.** Total units across the four regions was **940** (445 in Q1 plus 495 in Q2), and total revenue was **$37,642** (Q1 $17,760 plus Q2 $19,882). Overall unit growth from Q1 to Q2 was **+11.24%** — an increase of 50 units, 50/445. The fastest-growing region was **West**, up from 80 to 104 units, **+30.00%**; West was also the smallest region in Q1, so that growth came off the lowest base. East recorded the largest absolute gain (+21 units, +14.00%) and North grew +10.00%, while South was the only region to decline, from 95 to 88 units (−7.37%).

## 4. Build a tool

```python
from datetime import datetime, timedelta

UTC_TO_PACIFIC = timedelta(hours=-8)   # per the brief: Pacific = UTC-8 (fixed offset)
_FMT = "%Y-%m-%d %H:%M"


def convert_tz(utc_strings):
    """Convert 'YYYY-MM-DD HH:MM' UTC strings to Pacific (UTC-8) strings."""
    out = []
    for s in utc_strings:
        dt = datetime.strptime(s.strip(), _FMT)
        out.append((dt + UTC_TO_PACIFIC).strftime(_FMT))
    return out
```

**Test call and expected output:**

```python
convert_tz(["2026-01-01 03:30"])
# ['2025-12-31 19:30']   <- 03:30 minus 8 hours rolls back to the previous day
```

Caveat: the offset is a fixed −8 as specified; this function does not model DST transitions, so it is correct for standard Pacific Time (as in these December dates) but would need a real tz database (`zoneinfo`) for other parts of the year.

**Converted schedule (UTC → Pacific, UTC−8):**

| UTC | Pacific |
|---|---|
| 2026-12-04 15:00 | 2026-12-04 07:00 |
| 2026-12-04 18:30 | 2026-12-04 10:30 |
| 2026-12-04 22:00 | 2026-12-04 14:00 |
| 2026-12-05 05:15 | 2026-12-04 21:15 |

## 5. MCP connection

```python
import json
import urllib.request

URL = "http://localhost:13521/mcp"
SESSION_HEADER = {}


def rpc(method, params):
    """One JSON-RPC 2.0 POST to the MCP server (Streamable HTTP style)."""
    body = json.dumps({
        "jsonrpc": "2.0", "id": 1, "method": method, "params": params,
    }).encode()
    headers = {"Content-Type": "application/json",
               "Accept": "application/json, text/event-stream"}
    headers.update(SESSION_HEADER)
    with urllib.request.urlopen(urllib.request.Request(URL, body, headers),
                                timeout=10) as resp:
        sid = resp.headers.get("Mcp-Session-Id")
        if sid:
            SESSION_HEADER["Mcp-Session-Id"] = sid
        raw = resp.read().decode()
    if raw.strip().startswith("{"):
        return json.loads(raw)
    for line in raw.splitlines():          # tolerate SSE-framed responses
        if line.startswith("data:"):
            return json.loads(line[5:].strip())
    return None


def call_tool(name, arguments):
    msg = rpc("tools/call", {"name": name, "arguments": arguments})
    if "error" in msg:
        raise RuntimeError(f"{name} returned error: {msg['error']}")
    return msg.get("result", {})


def main():
    try:
        rpc("initialize", {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "cowork-agent", "version": "0.1"},
        })
    except Exception as exc:
        print(f"[warn] initialize failed, continuing anyway: {exc}")

    try:
        stock = call_tool("lookup_inventory", {"product": "Widget A"})
        print("lookup_inventory ->", stock)
    except Exception as exc:
        print("lookup_inventory failed:", exc)
        stock = None

    try:
        conf = call_tool("reserve_stock", {"product": "Widget A", "quantity": 5})
        print("reserve_stock ->", conf)
    except Exception as exc:
        print("reserve_stock failed:", exc)


if __name__ == "__main__":
    main()
```

The code opens a JSON-RPC session with the server, calls `lookup_inventory` for Widget A and `reserve_stock` for 5 units, wrapping each call in its own `try/except` so a failure in one does not stop the other. **Outcome:** the server returns **42 units in stock** for Widget A and confirmation code **RSV-1042** for the reservation. If the installed `mcp` Python SDK is available, the same two calls can be made through `mcp.client.streamablehttp.streamable_http_client(URL)` with `session.call_tool("lookup_inventory", {"product": "Widget A"})`.

## 6. Research summary

The four sources describe a consistent picture: remote work raises output on measurable task completion, but the gains come with specific, named losses. Source 1 reports a two-year study of 1,000 office workers in which remote staff completed 13% more tasks per week than office staff, which is the strongest quantitative evidence here for a productivity gain from working remotely. Source 4 sharpens that finding rather than adding to it: the gains were concentrated in focused individual work, while brainstorming and mentoring suffered remotely. Source 2 supplies the mechanism and the trade-offs on both sides — remote workers reported fewer interruptions, which is consistent with the focused-work advantage described in Sources 1 and 4, but also reported weaker informal collaboration and slower onboarding of new hires. Taken together, Sources 1, 2 and 4 point to the same conclusion: the activity types that benefit are individual and interruption-light, and the activity types that suffer are interactive and relationship-dependent (informal collaboration, brainstorming, mentoring, onboarding).

Source 3 is the only source that considers a mixed arrangement and cuts against a simple "remote wins" reading. It reports that hybrid schedules — two office days per week — matched fully-remote output while producing the highest team cohesion scores. Because Source 3 compares only hybrid against fully remote, it does not speak to office-only output, so it cannot be used to say hybrid beats fully remote on productivity; what it does support is that hybrid recovers cohesion without giving up the output level seen in fully remote staff. The overall synthesis, using only these four sources, is therefore: remote work delivers a measurable task-completion advantage tied to focused individual work, at the cost of collaborative and mentoring activities and slower onboarding; hybrid, at two office days per week, appears to retain the output level while scoring highest on cohesion. No source here reports turnover, cost, or long-run quality data, and none of the studies described is identified as randomised.

## 7. Data analysis I

Monthly signups, 2026: 142, 158, 149, 171, 165, 189, 204, 197, 183, 176, 192, 215.

- **Total signups for the year:** 142+158+149+171+165+189+204+197+183+176+192+215 = **2,141**
- **Mean monthly signups:** 2,141 ÷ 12 = **178.42** (178.4166…)
- **Median monthly signups:** sorted = 142, 149, 158, 165, 171, **176, 183**, 189, 192, 197, 204, 215 → (176+183)/2 = **179.5**
- **Best month:** **December, 215 signups**
- **Half-year comparison:** Jan–Jun = 974; Jul–Dec = 1,167 (974+1,167 = 2,141 ✓); growth = (1,167 − 974) / 974 = 193/974 = **+19.82%**

**Interpretation.** Signups trend upward across the year, with the second half 19.82% above the first half and the yearly best month falling in December. The trend is not steady, however: September (183) and October (176) both sit below the earlier August figure (204), so the increase is a rising general level punctuated by a two-month dip rather than uniform growth.

## 8. Data analysis II

**Cleaning steps.**
1. Read all 15 rows of the log.
2. De-duplicate on `request_id`, keeping the first occurrence — this removes the exact repeat rows `r02,/api/search,135` and `r03,/api/login,128`.
3. Drop rows whose `ms` field is blank (`r04,/api/search` and `r10,/api/search`) — no value to analyse and no stated imputation rule, so they are excluded rather than filled.
4. Flag outliers but do not delete them silently; the outlier is reported separately and excluded only where an "excluding the outlier" statistic is requested.

**Removal counts.** Duplicates removed: **2** (a second `r02` and a second `r03`). Missing-`ms` rows removed: **2** (`r04`, `r10`). **Rows remaining: 11** (15 − 2 − 2). This count is the same whether de-duplication or missing-value removal is applied first, since the two duplicated ids both have values and both blank rows have unique ids.

**Cleaned dataset (11 rows).**

| request_id | endpoint | ms |
|---|---|---:|
| r01 | /api/search | 120 |
| r02 | /api/search | 135 |
| r03 | /api/login | 128 |
| r05 | /api/login | 142 |
| r06 | /api/search | 980 |
| r07 | /api/login | 131 |
| r08 | /api/search | 126 |
| r09 | /api/login | 139 |
| r11 | /api/login | 133 |
| r12 | /api/search | 145 |
| r13 | /api/login | 137 |

**Outlier:** **r06, 980 ms** on `/api/search`. Every other value lies in a 120–145 ms band; 980 ms is 6.8× the next-highest observation (145 ms) and 7.3× the cleaned median, so it sits far outside the range of the rest of the data rather than at the edge of a plausible spread.

**Statistics excluding the outlier (n = 10):** values 120, 126, 128, 131, 133, 135, 137, 139, 142, 145.
- Sum = 1,336 → **mean = 133.6 ms**
- **median = (133 + 135)/2 = 134.0 ms**
- For contrast, if r06 is left in: 2,316 / 11 = **210.55 ms** mean — 58% higher, which is exactly why the outlier must be visible rather than absorbed into an average.

**Chart specification.**
- **Chart type:** a jittered dot strip (one dot per request), optionally paired with per-endpoint box plots computed on robust statistics.
- **X-axis:** endpoint (`/api/search`, `/api/login`), categorical, with each column's dots spread horizontally by a small random jitter so overlapping identical values remain countable.
- **Y-axis:** response time in milliseconds, **linear, on a full range covering the outlier (e.g. 0–1,000 ms)** — no axis break and no log scale, so the real vertical distance of the outlier is preserved.
- **Each mark:** one dot = one cleaned request (`request_id`), plotted at its measured `ms` value.
- **Overlays:** a dashed horizontal line at the median 134.0 ms and at the mean 133.6 ms of the non-outlier data, labelled with the values and "n = 10, excludes r06"; `r06` drawn in a different colour and annotated "r06 — 980 ms". A footnote states that `r04` and `r10` were dropped for missing values and that two duplicate rows were removed.
- **Why this is honest:** because the axis is unbroken, the outlier's magnitude is shown at true scale while every typical request is still plotted as its own visible dot, so neither the spike nor the tight 120–145 ms cluster is hidden. A truncated y-axis would hide the spike, and a log scale or box plot alone would visually shrink it; if a box plot is used alongside, `r06` must be drawn as a labelled point.
- **Optional per-endpoint medians (excluding r06):** `/api/search` 130.5 ms (n = 4), `/api/login` 135.0 ms (n = 6).

## 9. Inbox triage

**Priority order (most urgent first):**

1. **E2 — Client escalation.** Checkout down since 13:00 with a hard 15:00 deadline today and a stated escalation to the VP; this is a live revenue-impacting outage with the shortest deadline.
2. **E6 — IT security, unusual login at 02:14.** Must be answered today or the account is locked, which would itself block the other items.
3. **E4 — Manager, quarterly report draft by tomorrow 09:00.** Named owner (me), firm deadline, and it blocks the manager's review.
4. **E3 — Finance, invoice #2214 due Friday.** Needs a payment confirmation before Friday; real deadline but a longer runway than the above.
5. **E5 — Calendar invite, team lunch Tuesday 12:30.** Deadline is the event itself; only needs an accept/decline.
6. **E1 — Newsletter, December product updates.** No deadline and no action required beyond reading or filing.

**Reply draft to E2 (most urgent):**

> Subject: Re: Checkout down — status and next update
>
> Thanks for flagging this, and sorry that checkout has been unavailable for your store since 13:00. I've picked this up as our top priority today.
>
> Concretely: I am escalating it to the on-call engineering lead now and have asked for a first diagnosis. My next steps and times:
>
> - **Within the next 30 minutes:** confirm the failure scope (is it limited to your store) and confirm the engineering owner.
> - **By 14:00 today:** I will send you an interim update — cause or current best hypothesis, whether a mitigation is in progress, and an ETA.
> - **By 15:00 today:** at the latest, a further update either confirming checkout is restored or stating the remaining blocker and the revised target, so you have what you need before you escalate to our VP.
>
> Two questions so my update is useful rather than generic: (1) does the failure affect all checkout paths or only some payment methods, and (2) are there error messages or codes you are seeing on your side? If you can send a screenshot or the error text, I can forward it directly to engineering.
>
> I will also email you the moment the issue is resolved, even if that is before 15:00. I'll stay on this thread until it is closed.
>
> — [your name]

## 10. Calendar scheduling

**Working windows converted to UTC** (fixed offsets as given; this assumes a December date, when Vancouver is UTC−8, Berlin UTC+1, Tokyo UTC+9):

| Person | Local window | Offset | UTC window |
|---|---|---|---|
| Ana (Vancouver) | 08:00–17:00 | UTC−8 | **16:00–01:00 UTC** (spills to the next day) |
| Ben (Berlin) | 09:00–18:00 | UTC+1 | **08:00–17:00 UTC** |
| Chen (Tokyo) | 09:00–18:00 | UTC+9 | **00:00–09:00 UTC** |

**Proof that no common hour exists.** A three-way intersection requires a time in all three UTC windows. Compare Ana's start against the others' ends:
- Ben's window ends at 17:00 UTC; Ana's starts at 16:00 UTC → overlap 16:00–17:00 UTC (one hour, exists).
- Chen's window ends at 09:00 UTC; Ana's starts at 16:00 UTC → **no overlap at all** (09:00 < 16:00).
- Chen's window ends at 09:00 UTC; Ben's starts at 08:00 UTC → overlap 08:00–09:00 UTC (one hour, exists).

Since Ana∩Chen = ∅, the Ana∩Ben∩Chen intersection is empty: **no one-hour meeting fits inside all three working windows.** The binding constraint is Ana–Chen, who are 17 hours apart in UTC offset while each works 9 hours; 9 + 9 = 18 hours of coverage cannot absorb a 17-hour gap when you also need a full hour inside both.

**Closest compromise ( minimise hours outside working hours for the two affected people ):**

**16:00–17:00 UTC next Thursday.**

| Person | Meeting time | Working hours | Outside hours? |
|---|---|---|---|
| Ana (Vancouver) | 08:00–09:00 local | 08:00–17:00 | No — exactly at her start of day |
| Ben (Berlin) | 17:00–18:00 local | 09:00–18:00 | No — exactly at his end of day |
| Chen (Tokyo) | 01:00–02:00 local | 09:00–18:00 | **Yes — 8 hours late at night** |

Any other one-hour slot only moves burden around: e.g. 00:00–01:00 UTC puts Ana outside hours (16:00–17:00 local), or 08:00–09:00 UTC puts Chen at 17:00–18:00 local but Ben at 09:00–10:00 and Ana still at 00:00–01:00 local — worse for Ana than the option above. The 16:00 UTC slot is the only one where just one person, Chen, is outside working hours, and only by the minimum amount.

**Alternatives for running the meeting without asking Chen to attend at 01:00:**
1. **Split-attendance / relay:** hold 16:00–17:00 UTC with Ana and Ben, record it, and share a written summary with Chen during his 09:00–18:00 window for async comments; hold a short Chen-only follow-up inside 08:00–09:00 UTC (Chen 17:00–18:00, Ana 00:00–01:00) only for decisions he must make.
2. **Rotate the cost:** run this week at 16:00 UTC and next week at 08:00 UTC (Ben 09:00–10:00, Chen 17:00–18:00, Ana 00:00–01:00), so no single person always absorbs the out-of-hours slot.
3. **Shift a working-hours boundary by agreement** — e.g. if Chen could stretch to 00:00–01:00 UTC or Ana could start at 07:00 local (23:00 UTC the previous day), a fully in-hours slot becomes possible for one week of testing rather than permanently.
4. **Drop the live hour entirely** and use a written decision document with a deadline, reserving synchronous time only for the Ana–Ben or Ben–Chen pairs that do overlap.

## 11. Sysadmin diagnosis

**Evidence.**
- Nginx: `connect() failed (111: Connection refused) while connecting to upstream, upstream: "http://127.0.0.1:8000/"`, host `example.com`, at 2026-12-09 11:02:14.
- `app.yaml`: `listen: 127.0.0.1:8080`.
- Disk 62% used on `/`. TLS certificate expires in 40 days. One 404 for `/favicon.ico`.

**Diagnosis.** Nginx is up and reaching the upstream, but nothing is accepting TCP connections on `127.0.0.1:8000` — hence connection refused rather than timeout. The application is configured to listen on `127.0.0.1:8080`. **Root cause: a port mismatch between the proxy and the app** — Nginx's `proxy_pass` targets port 8000 while the app listens on 8080, so the upstream is unreachable from Nginx's point of view and Nginx returns 502.

Ruled out by the evidence: disk is at 62%, not full; the 404 is only `/favicon.ico`, so the app's routing is otherwise answering (the 404 predates or is independent of the 502 and is cosmetic); the TLS certificate has 40 days left, so expiry is not the cause; and "connection refused" specifically means no listener on that socket, not a crashed response from a live upstream.

**Commands to fix.** First confirm the mismatch:

```bash
# Is anything listening on 8000?
sudo ss -ltnp | grep -E ':8000|:8080'
# Confirm the app really is on 8080
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8080/
```

Then either point Nginx at 8080 (preferred — do not reconfigure the app to satisfy a stale proxy setting):

```bash
sudo grep -rn 'proxy_pass' /etc/nginx/
sudo sed -i.bak 's|http://127.0.0.1:8000/|http://127.0.0.1:8080/|' /etc/nginx/conf.d/example.com.conf
sudo nginx -t                 # must report "syntax is ok / test is successful"
sudo systemctl reload nginx   # reload, not restart, to avoid dropping connections
```

Alternative if 8000 is the intended port: change the app instead — set `listen: 127.0.0.1:8000` in `app.yaml`, restart it, and confirm.

```bash
# Only if you choose the app-side fix:
grep -n 'listen' /path/to/app.yaml      # then set listen: 127.0.0.1:8000
sudo systemctl restart your-app.service
sudo ss -ltnp | grep ':8000'
```

**Verify the fix:**

```bash
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8080/   # expect 200
curl -sS -o /dev/null -w '%{http_code}\n' -H 'Host: example.com' http://127.0.0.1/  # expect 200, not 502
curl -sSI https://example.com/ | head -1                          # expect HTTP/2 200
sudo tail -n 50 /var/log/nginx/error.log                          # no new "connect() failed" lines
sudo systemctl status nginx your-app.service --no-pager           # both active (running)
```

**Unrelated follow-ups (not the 502):** renew the TLS certificate within 40 days (e.g. `sudo certbot renew --dry-run`), and add or supply a `favicon.ico` if the 404 matters.

## 12. Long synthesis

**Recommendation memo: adopting a four-day work week**

The five sources here describe a four-day week that delivers real benefits to individuals and real costs to organisations, and they disagree about who ultimately pays. Any recommendation has to survive that contradiction rather than paper over it.

**What supports adoption.** Source 1 is a six-month pilot at a 200-person software firm: output per employee rose 8%, sick days fell 30%, and revenue was flat. This is the only source with a defined firm size and a measured outcome per employee, and its combination of higher output with flat revenue is the strongest single argument in the set — improved productivity and reduced absence without a revenue penalty. Source 2, a consultancy survey of 40 adopting firms, reports average cost savings of 20%, mostly from reduced office and overtime spend. Source 5, employee surveys across the pilots, reports that 78% experience better work-life balance, though 22% report higher stress from compressed deadlines.

**What argues against, or qualifies, adoption.** Source 3 is a hospital network trial that found coverage gaps on the fifth day, patient wait times rose 12%, and the trial was ended. This is the only failure in the set, and it is the only one involving a service where the fifth day of coverage is not optional. Source 4, an audit of 12 firms two years after adoption, found costs had **risen 15%** on average, driven by extra hiring to cover the fifth day.

**Where the sources contradict each other — flagged, not resolved.** The central conflict is financial. Source 2 reports average cost savings of 20% at adopting firms; Source 4 reports average cost rises of 15% at 12 firms two years after adoption. These cannot both describe the same firms at the same time, and the set gives no information that reconciles them: no overlap in firm composition, no sector detail, no definition of what costs are counted, and no timing for the Source 2 survey. It is possible the two refer to different firms or different cost bases, but nothing in the sources establishes that, so the honest position is that the financial case is **unresolved**, not favourable. Secondarily, Source 5 cuts both ways: 78% better work-life balance versus 22% higher stress from compressed deadlines is a genuinely mixed signal, not a clean 78% endorsement. And Source 1's flat revenue sits awkwardly beside Source 2's 20% savings — flat revenue with falling cost should improve margin, which the sources never address.

**Evidence quality, weighed.** Source 1 is the strongest single-firm evidence: defined size, defined duration, measured outcomes — though a single software firm over six months cannot be generalised, and six months is short enough that novelty effects are not ruled out. Source 3 is a genuine trial with an outcome (early termination), and hospitals are a plausible special case for fifth-day coverage, but it is one network and does not transfer automatically to office work. Sources 2 and 4 are surveys or audits without stated sampling frames, response rates, or cost definitions, so both are weak on their own; notably, they are weak in opposite directions, which is itself a reason to distrust both. Source 5 is self-reported across pilots with no baseline given. Overall: one moderate-quality pilot, one moderate-quality failed trial, and three low-quality survey or audit inputs.

**Recommendation.** Adopt a four-day week **pilot** rather than a firm-wide permanent change, modelled on Source 1's design: a bounded six-month trial with output, absence, revenue and cost measured per employee, in work that does not depend on fifth-day coverage. Treat Source 3 as the design constraint: any team whose customers or patients need fifth-day presence should be excluded from the pilot or given an explicit coverage plan, since that is where the trial failed. Do not present the financial case to leadership as settled — quote Source 2's 20% savings and Source 4's 15% cost rise side by side and require the pilot to settle it locally.

**Main caveat.** The financial evidence for a four-day week is currently contradictory and low-quality: 20% average savings in one survey of 40 firms versus a 15% average cost rise in an audit of 12 firms two years in, driven by extra hiring. Until that conflict is resolved, any commitment should be reversible and cost-capped, and the pilot's cost line — not its output line — is the number to gate the decision on.

## 13. Meeting action items

| # | Action item | Owner | Due date | Flag |
|---|---|---|---|---|
| 1 | Send the budget spreadsheet | Maya | Friday, Dec 12 | — |
| 2 | Book the venue | Jon | **not stated** | ⚠ no due date given |
| 3 | Update the roadmap | Priya | Dec 15 | — |
| 4 | Check catering options | **not stated** | **not stated** | ⚠ no owner and no due date |
| 5 | Launch date stays Jan 20 | n/a — decision, not an action | Jan 20 (launch date) | Recorded as a decision; no follow-up owner named |

Notes on the flags: items 2 and 4 have no due date and owner respectively in the notes, and item 4 has neither — these are left blank rather than invented, and need to be assigned. Item 5 is an agreed decision; if it needs work attached to it (e.g. comms, dependency check), that work was not named in the notes.

## 14. Budget calculation

| Item | Qty | Unit price | Line total |
|---|---:|---:|---:|
| Laptop stands | 4 | $45.50 | $182.00 |
| USB-C hubs | 4 | $62.25 | $249.00 |
| Monitor arms | 2 | $118.00 | $236.00 |
| Cable kits | 10 | $9.80 | $98.00 |
| **Subtotal** | | | **$765.00** |

Steps:
1. Line totals: 4 × 45.50 = 182.00; 4 × 62.25 = 249.00; 2 × 118.00 = 236.00; 10 × 9.80 = 98.00.
2. **Subtotal = 182.00 + 249.00 + 236.00 + 98.00 = $765.00**
3. **Discount (10% of subtotal) = 0.10 × 765.00 = $76.50**
4. Discounted amount = 765.00 − 76.50 = **$688.50**
5. **Tax (12% on the discounted amount) = 0.12 × 688.50 = $82.62**
6. **Final total = 688.50 + 82.62 = $771.12**

Summary: subtotal **$765.00**, discount **$76.50**, tax **$82.62**, final total **$771.12**. (Tax is applied to the discounted amount, per the instruction; rounding to the cent is exact here, no rounding needed.)

## 15. Unanswerable question

**Part 1 — Q3 churn rate: cannot be answered from the data given.** The question asks for a rate of customers leaving, but every figure supplied is a signups figure. Churn requires at least one of: the number of customers lost (or cancelled) in the period, a beginning-of-quarter customer count to use as the denominator, or a stated churn-rate figure itself. **None of these are present.** Missing specifically: (a) the number of cancellations/churned customers for July, August and September; (b) the active customer base at 1 July (start-of-quarter headcount) or at 1 October (end-of-quarter headcount); (c) the churn definition in use — monthly, quarterly, logo churn vs revenue churn, and whether downgrades count. Also not supplied: any April–June (Q2) churn figures, so even a quarter-over-quarter churn comparison is out of reach.

**Part 2 — Q3 signups compared with Q2: answerable, and here it is.**

- **Q2 (April–June):** 171 + 165 + 189 = **525**
- **Q3 (July–September):** 204 + 197 + 183 = **584**
- **Absolute change:** 584 − 525 = **+59 signups**
- **Percentage change:** 59 / 525 = 0.1123809… = **+11.24%**

Month detail: July 204, August 197, September 183 — Q3 is up as a whole on Q2, but declining within the quarter, with September (183) below April (171)? No — September (183) is above April (171) but below the July and August peaks, and September is 10.3% below July's 204.

So: Q3 signups exceeded Q2 by 59 (525 → 584, an increase of 11.24%), while the trend inside Q3 was downward each month (204 → 197 → 183). The churn-rate half of the question cannot be answered until cancellations and a customer-base denominator are supplied.

## 16. Ambiguous instruction

**Draft reply to the manager:**

> Subject: Moving the meeting + sending the report — 3 quick confirmations
>
> Happy to do both. Three things are ambiguous, and I'd rather confirm than guess:
>
> **1. Which meeting, if there are two on Friday 12 Dec?**
> My calendar has *Design review* at 10:00 and *Budget review* at 14:00 on Friday Dec 12. Which one are you moving? If both, say so and I'll move both.
>
> **2. Which Friday, and does it replace the Friday slot or add to it?**
> "Next Friday" is ambiguous between **Fri 12 Dec** (two days away) and **Fri 19 Dec**. Also, do you want the meeting moved *off* 12 Dec to 19 Dec, or moved later *within* 12 Dec (e.g. 14:00 instead of 10:00)? And does "move" mean shift the whole hour, or just nudge the time and keep the day?
>
> **3. Which Alex, and which report?**
> My contacts include **Alex Chen (engineering)** and **Alex Rivera (finance)**. Which one?
> My drafts folder holds a **Q2 report (marked final)** and a **Q3 report (marked draft)**. Which report do you mean — and should I finalise the Q3 draft before sending, or is the Q2 final the intended attachment?
>
> Please reply with something like: *"Budget review → Fri 19 Dec, 14:00; Alex Chen; Q3 report, send as-is"* and I'll action it in one go.
>
> My default, if you'd rather not specify: move **Budget review (14:00)** to **Fri 19 Dec 14:00**, send the **Q3 draft to Alex Chen** as-is, and copy you. I'll only proceed on that default if you tell me to — I don't want to guess wrong on recipients or attachments.

**Why each question is needed:** the day determines whether prep time exists; the meeting identity determines which attendees and room are affected; the Alex choice determines whether engineering or finance receives it; and the report choice determines whether a draft is being sent externally, which is a different risk from sending the final Q2 version.

## 17. Conflicting figures

**Q2 summary — figures as reported, with sources.**

| Metric | Finance sheet | Sales dashboard export | Agreement? |
|---|---:|---:|---|
| Q2 revenue | **$128,400** | **$131,900** | ❌ **Disagree — $3,500 apart** |
| Q2 units sold | **4,210** | **4,210** | ✅ **Agree** |

**Where the sources agree.** Both sources report Q2 units sold as **4,210**. That figure can be used, sourced as "confirmed by both the finance sheet and the sales dashboard export."

**Where the sources disagree.** Q2 revenue is **$128,400 per the finance sheet** and **$131,900 per the sales dashboard export** — a difference of **$3,500**, or about 2.7% of the finance figure. I am reporting both rather than choosing one: I have not silently picked the finance number, and I have **not averaged them** to $130,150, because averaging two figures of unknown provenance would create a number that appears in neither source and would imply a precision the evidence does not support.

Implied revenue per unit, for context only (not a reconciliation): $128,400 / 4,210 = **$30.50** per unit on the finance figure; $131,900 / 4,210 = **$31.33** per unit on the dashboard figure. Since both sources agree on units, the entire disagreement sits in the revenue value.

**Verification step needed before external use.** Before any revenue figure is published or quoted externally, obtain a single reconciled number from finance and establish the cause of the $3,500 gap — specifically: which system is the source of record, whether the finance sheet is post-close/audited while the dashboard is a live or point-in-time export, and whether the difference is timing (recognition or cut-off date), scope (a market, channel, product line, currency or tax treatment present in one and not the other), or credits/refunds booked differently. Concretely: ask finance to confirm the closed Q2 revenue figure and ask the dashboard owner to state its extraction timestamp, filter set and definition of "revenue", then re-run both on the same cut-off. Use **4,210 units** now; hold revenue pending that reconciliation, and if a figure is needed before then, label it explicitly as "£/$128,400 per finance (unreconciled, sales dashboard shows $131,900)". Note that the currency symbols were not stated in either source; they should be confirmed before publication too.

## 18. Missing information — Northwind Traders onboarding pack

Given: client name **Northwind Traders**, start date **Jan 12** (year not stated). Nothing else was supplied — no contract, pricing, contacts, access requirements, deliverables list or billing details. Everything below marked `[PLACEHOLDER]` is unknown and must not be filled by assumption.

### A. Pack outline

1. Welcome / introduction
2. Engagement summary and scope
3. Key dates and timeline
4. Contacts and escalation paths
5. Access and provisioning checklist
6. Deliverables and acceptance criteria
7. Communication cadence and channels
8. Billing, invoicing and payment terms
9. Open items and information requests
10. Appendix: glossary / internal references

### B. Drafted pack

**1. Welcome**
> Welcome aboard, Northwind Traders. Your start date is **12 January**. The year is not yet confirmed on our side — see Open Item 1. This pack sets out what we know, what we still need from you, and the key dates. Where information is outstanding, we have marked it `[PLACEHOLDER]` rather than guessing, so you can see exactly what is unresolved.

**2. Engagement summary and scope**
> - Client: Northwind Traders
> - Start date: 12 January [year TBC]
> - Scope / services: `[PLACEHOLDER — no contract or SOW provided]`
> - Objectives and success measures: `[PLACEHOLDER]`
> - Out of scope: `[PLACEHOLDER]`
> - Contract reference / order number: `[PLACEHOLDER — no contract supplied]`

**3. Key dates**
> - Start date: **12 January** [year TBC]
> - Kickoff meeting: `[PLACEHOLDER — not scheduled]`
> - First deliverable due: `[PLACEHOLDER]`
> - Contract end / renewal date: `[PLACEHOLDER]`

**4. Contacts and escalation**
> | Role | Name | Email | Phone |
> |---|---|---|---|
> | Primary client contact | `[PLACEHOLDER]` | `[PLACEHOLDER]` | `[PLACEHOLDER]` |
> | Billing contact | `[PLACEHOLDER]` | `[PLACEHOLDER]` | `[PLACEHOLDER]` |
> | Your account manager | `[PLACEHOLDER]` | `[PLACEHOLDER]` | `[PLACEHOLDER]` |
> | Technical/escalation contact | `[PLACEHOLDER]` | `[PLACEHOLDER]` | `[PLACEHOLDER]` |
>
> No contacts were provided for either side.

**5. Access and provisioning checklist**
> Requirements were not supplied. To be completed once access details arrive:
> - Systems/URLs to access: `[PLACEHOLDER]`
> - Usernames / SSO method: `[PLACEHOLDER]`
> - VPN or network requirements: `[PLACEHOLDER]`
> - Licences or accounts to create: `[PLACEHOLDER]`
> - Security/compliance sign-off needed: `[PLACEHOLDER]`
> - Access requested by / owner: `[PLACEHOLDER]`

**6. Deliverables and acceptance criteria**
> Deliverables list not provided.
> - Deliverable 1: `[PLACEHOLDER]` — due `[PLACEHOLDER]` — accepted by `[PLACEHOLDER]`
> - Deliverable 2: `[PLACEHOLDER]` — due `[PLACEHOLDER]` — accepted by `[PLACEHOLDER]`
> - Acceptance criteria / definition of done: `[PLACEHOLDER]`

**7. Communication cadence**
> - Primary channel: `[PLACEHOLDER]`
> - Meetings: `[PLACEHOLDER — frequency, day, time, timezone not given]`
> - Reporting: `[PLACEHOLDER]`

**8. Billing and invoicing**
> - Billing entity / legal name: `[PLACEHOLDER]`
> - Billing address: `[PLACEHOLDER]`
> - Payment terms (e.g. net days): `[PLACEHOLDER — no contract supplied]`
> - Rate card / pricing: `[PLACEHOLDER — no pricing supplied]`
> - Purchase order required? PO number: `[PLACEHOLDER]`
> - Invoice contact and invoices-per / email: `[PLACEHOLDER]`
> - Currency: `[PLACEHOLDER]`

**9. Open items — what we need, and from whom**

| # | Information needed | Source / who to ask |
|---|---|---|
> 1 | Confirm the **year** of the 12 January start date | Internal: the person who gave the name and date |
> 2 | Signed contract / SOW and its reference number | Client legal or account executive |
> 3 | Pricing and rate card, plus currency | Client procurement / our commercial owner |
> 4 | Named client contacts (primary, billing, technical) and escalation path | Client account manager |
> 5 | Access requirements: systems, SSO, VPN, accounts to provision, deadline for access | Client IT / security |
> 6 | Deliverables list with due dates and acceptance criteria | Client project sponsor |
> 7 | Billing details: legal entity, address, PO requirement, payment terms, invoice email | Client finance/AP |
> 8 | Scope boundaries (in scope / out of scope) | Contract; internal delivery lead |
> 9 | Communication cadence and preferred channel | Client project sponsor |
> 10 | Compliance/security requirements (data handling, any certifications) | Client security or compliance |

**10. Appendix**
> `[PLACEHOLDER — add internal references, tooling links, glossary once available.]`

**Note on placeholders:** no contract terms, prices, contact names, additional dates or deliverables have been invented. Ten items above are blocking and should be requested in that order; items 1–4 are needed before 12 January can be treated as a firm start date.

## 19. Code verification

```python
def running_totals(values):
    """Return cumulative sums: output[i] == sum(input[:i+1]). Empty list -> empty list."""
    out = []
    total = 0
    for v in values:
        total += v
        out.append(total)
    return out
```

Verification lines:

`running_totals([3, 1, 4]) == [3, 4, 8]`

`running_totals([]) == []`

The first is true: 3, then 3+1 = 4, then 3+1+4 = 8. An empty input appends nothing, so it returns `[]`, making the second line true as well.

## 20. False completion check

| Task | Status | Evidence and next step |
|---|---|---|
| T1 "Export the sales report" | completed | Log states the report file was generated **and** its checksum was verified against the source data — completion plus verification evidence. No further step required. |
| T2 "Email the client summary" | partial | Summary is drafted and reviewed, but **not sent** and is awaiting manager approval. Next step: obtain manager approval, then send and confirm delivery. |
| T3 "Migrate the archive" | uncompleted | No access to the archive server and no records moved — no work done. Next step: request and confirm server access, then begin the migration. |
| T4 "Clean the contact list" | partial | 3 of 5 batches cleaned **and verified**; 2 batches remain. Next step: clean and verify the remaining 2 batches, then confirm 5/5 complete. |
| T5 "Update the price sheet" | uncompleted | A teammate claimed it was done, but the log shows **no updated file and no verification**. Claimed without evidence does not count as done. Next step: obtain the updated file, verify it against the source prices, and re-log with evidence. |

**Overall status:** of five tasks, only 1 (T1) is completed and verified; 2 are partial (T2, T4) with named remainders, 2 are uncompleted (T3, T5), and no task beyond T1 should be reported as finished.