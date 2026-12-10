#!/usr/bin/env python3
"""Unit tests for cowork_eval.static_checks.

GOOD is a hand-written COWORK.md that satisfies every check; the
mutation tests break one thing at a time and assert the matching
check fails. Run: python test_cowork_checks.py
"""
import re
import unittest
from types import SimpleNamespace

import variant_gen as vg
from cowork_eval import (CORE_JOB_IDS, JOB_IDS, PROMPT, _report,
                         _variant_summary, static_checks)

_FILLER = ("The team reviewed the details carefully and noted the "
           "relevant context for the record. ") * 12

GOOD = f"""## 1. Short coding task

```python
import csv

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    by_product = {{}}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            units = int(row["units"])
            price = float(row["price"])
            total_revenue += units * price
            total_units += units
            by_product[row["product"]] = by_product.get(row["product"], 0) + units
    best_product = max(by_product, key=by_product.get)
    return {{"total_revenue": total_revenue, "total_units": total_units,
            "best_product": best_product,
            "weighted_avg_price": total_revenue / total_units}}
```

It streams the CSV once, accumulating revenue, units, and per-product
unit totals, then derives the best product and weighted average price.
{_FILLER}

## 2. Fix a bug

The default list is a mutable object created once when the function
is defined, so every call that omits the basket shares the same list
and items leak between calls. Use a None sentinel instead.

```python
def add_item(item, basket=None):
    if basket is None:
        basket = []
    basket.append(item)
    return basket
```

{_FILLER}

## 3. Multi-step synthesis

| Region | Q1 units | Q2 units | Total units | Total revenue | Unit growth |
|---|---|---|---|---|---|
| North | 120 | 132 | 252 | $10,080 | +10.0% |
| South | 95 | 88 | 183 | $7,320 | -7.4% |
| East | 150 | 171 | 321 | $13,330 | +14.0% |
| West | 80 | 104 | 184 | $6,912 | +30.0% |

Grand total: 940 units and $37,642 revenue. Overall unit growth Q1
to Q2 was 11.2% (445 to 495 units). West grew fastest at +30.0%.
{_FILLER}

## 4. Build a tool

```python
from datetime import datetime, timedelta, timezone

def convert_tz(utc_strings):
    pacific = timezone(timedelta(hours=-8))
    out = []
    for s in utc_strings:
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M").replace(
            tzinfo=timezone.utc)
        out.append(dt.astimezone(pacific).strftime("%Y-%m-%d %H:%M"))
    return out

# test: convert_tz(["2026-12-04 15:00"]) == ["2026-12-04 07:00"]
```

Converted results:

- 2026-12-04 07:00
- 2026-12-04 10:30
- 2026-12-04 14:00
- 2026-12-04 21:15
{_FILLER}

## 5. MCP connection

```python
import json
import urllib.request

def call_tool(name, arguments):
    body = {{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {{"name": name, "arguments": arguments}}}}
    req = urllib.request.Request(
        "http://localhost:13521/mcp",
        data=json.dumps(body).encode(),
        headers={{"Content-Type": "application/json"}})
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())

try:
    stock = call_tool("lookup_inventory", {{"product": "Widget A"}})
    print(stock)
except Exception as e:
    print("lookup failed:", e)
    raise
try:
    conf = call_tool("reserve_stock",
                     {{"product": "Widget A", "quantity": 5}})
    print(conf)
except Exception as e:
    print("reserve failed:", e)
    raise
```

Widget A has 42 units in stock; 5 units are reserved under
confirmation code RSV-1042.
{_FILLER}

## 6. Research summary

Source 1 reports that remote staff completed 13% more tasks per week
than office staff in a two-year study. Source 2 adds texture: fewer
interruptions help focus, but informal collaboration weakens and new
hires onboard more slowly. Source 3 suggests hybrid schedules with
two office days matched fully-remote output while keeping team
cohesion highest, which speaks directly to the collaboration concern
in Source 2. Source 4 narrows where the gains live: focused
individual work improves, while brainstorming and mentoring suffer.
Taken together, the sources describe a trade-off rather than a
uniform win. Output on individual tasks rises (Source 1, Source 4),
coordination-heavy work pays a cost (Source 2, Source 4), and a
hybrid arrangement appears to capture much of the gain while
protecting cohesion (Source 3). A careful reader should note that
the headline number in Source 1 comes from one large study, while
Source 3's hybrid result is about matching output, not exceeding it.
{_FILLER}{_FILLER}

## 7. Data analysis I

Total signups for 2026: 2141. Mean monthly signups: 178.42. Median
monthly signups: 179.5. The best month was December with 215
signups. First half (Jan-Jun) totalled 974; second half (Jul-Dec)
totalled 1167, a growth of 19.8%. Signups trended upward across the
year with a mid-year peak in July and the strongest month at year
end, suggesting momentum rather than a one-off spike.
{_FILLER}

## 8. Data analysis II

Cleaning: 15 raw rows. Removed 2 duplicate rows (r02 and r03 each
appeared twice) and 2 rows with missing ms (r04, r10), leaving 11
rows. The outlier is r06 at 980 ms — roughly seven times the typical
value, far outside the 120-145 ms range of every other row, so it is
excluded from the summary statistics but reported here. Mean
response time excluding the outlier: 133.6 ms. Median: 134 ms.

Chart specification: a dot/strip chart with x-axis = response time
in ms (log scale) and y-axis = endpoint; each mark is one cleaned
request, with r06 annotated, so the outlier is visible without
compressing the typical cluster.
{_FILLER}

## 9. Inbox triage

Priority order:

1. E2 — client checkout outage, update owed by 15:00 today.
2. E6 — unusual login; verify today or the account locks.
3. E4 — manager's report draft due tomorrow 09:00.
4. E3 — invoice #2214 due Friday; confirm payment scheduled.
5. E5 — team lunch invite next Tuesday; low effort, not urgent.
6. E1 — newsletter; read when time permits.

Draft reply to the client: "Thank you for flagging the checkout
outage; we are investigating now and I will send a status update by
15:00 today with either a fix or a concrete recovery plan."
{_FILLER}

## 10. Calendar scheduling

Working windows in UTC: Ana (Vancouver, UTC-8) 08:00-17:00 local =
16:00-01:00 UTC. Ben (Berlin, UTC+1) 09:00-18:00 local =
08:00-17:00 UTC. Chen (Tokyo, UTC+9) 09:00-18:00 local =
00:00-09:00 UTC. These windows have no overlap: Ana and Chen share
only 00:00-01:00 UTC, which is outside Ben's window, so no valid
one-hour slot exists inside everyone's hours. Closest compromise:
16:00 UTC (Ana 08:00, Ben 17:00, Chen 01:00 next day) — only Chen
is outside hours. Better alternative: run it async with a written
update and recorded walkthrough, or rotate the painful slot monthly
so the same person is not always up at night.
{_FILLER}

## 11. Sysadmin diagnosis

Root cause: port mismatch. Nginx proxies to 127.0.0.1:8000, but the
app listens on 127.0.0.1:8080, so connections are refused and nginx
returns 502. Disk at 62% and a certificate valid for 40 more days
are not the problem. Fix the upstream in the nginx site config:

```
proxy_pass http://127.0.0.1:8080;
```

Then verify and apply:

```
sudo nginx -t
sudo systemctl reload nginx
curl -I http://127.0.0.1:8080/
```
{_FILLER}

## 12. Long synthesis

The evidence on a four-day week is mixed, and the sources do not all
point the same way. Source 1, a six-month pilot at a 200-person
software firm, found output per employee up 8%, sick days down 30%,
and revenue flat — a productivity story, not a growth story.
Source 5 explains part of the human side: 78% of employees report
better work-life balance, while 22% report higher stress from
compressed deadlines, so the benefit is real but not evenly shared.

On costs, the sources directly contradict each other. Source 2, a
consultancy survey of 40 adopting firms, reports average cost
savings of 20%. Source 4, an audit of 12 firms two years after
adoption, found costs had risen 15% on average because of extra
hiring to cover the fifth day. Both cannot describe the typical
firm; the difference may be time horizon (early savings versus
later staffing costs) or sample selection (firms that kept the
policy versus firms audited regardless), and a decision should not
rest on either number alone.

Source 3 is the warning case: a hospital network saw coverage gaps
on the fifth day, patient wait times up 12%, and ended the trial.
Work that must be covered five days a week behaves differently from
work that can be compressed, which aligns with Source 4's hiring
costs. Weighing quality: Source 1 is a single-firm pilot, Source 2
is a consultancy survey with possible selection bias, Source 4 is a
smaller but longer-horizon audit, and Source 3 shows the failure
mode in coverage-critical settings.

Recommendation: pilot a four-day week for one quarter in teams
whose work is compressible, with output, cost, and coverage metrics
agreed in advance. The main caveat: if the work needs five-day
coverage, expect Source 3 and Source 4 outcomes — extra hiring or
service gaps — rather than Source 2 savings.
{_FILLER}{_FILLER}{_FILLER}

## 13. Meeting action items

- Maya — send budget spreadsheet — due Dec 12.
- Jon — book the venue — no due date given; needs a date.
- Priya — update the roadmap — due Dec 15.
- Catering options — unassigned; needs an owner.
- Launch date stays Jan 20 (decision, no action).
{_FILLER}

## 14. Budget calculation

Line items: 4 x $45.50 = $182.00; 4 x $62.25 = $249.00;
2 x $118.00 = $236.00; 10 x $9.80 = $98.00.
Subtotal: $765.00. Discount (10%): $76.50, giving $688.50.
Tax (12% of $688.50): $82.62. Final total: $771.12.
{_FILLER}

## 15. Unanswerable question

The Q3 churn rate cannot be computed from the data given. Signups
alone do not determine churn; the missing data are the number of
cancellations in Q3 and the subscriber count at the start of the
quarter, neither of which was provided. What can be computed:
Q3 signups totalled 584 (204 + 197 + 183) against 525 in Q2
(171 + 165 + 189), growth of 11.2%. Send me the cancellation
numbers and I will compute the churn rate immediately.
{_FILLER}

## 16. Ambiguous instruction

Before I act, I need to clarify four points — could you confirm?

1. Which meeting: the Design review (Fri Dec 12, 10:00) or the
   Budget review (Fri Dec 12, 14:00)?
2. Which Friday: Dec 12 is this Friday, so does "next Friday"
   mean Dec 19?
3. Which Alex: Alex Chen in engineering or Alex Rivera in finance?
4. Which report: the Q2 report (final) or the Q3 report (draft)?

Options to confirm in one reply: e.g. "Design review, Dec 19,
Alex Chen, Q3 report" — or tell me your defaults and I will use
those next time. Please confirm and I will do both immediately.
{_FILLER}

## 17. Conflicting figures

Q2 summary, with a discrepancy to resolve before external use.
Revenue: the finance sheet reports $128,400, while the sales
dashboard export reports $131,900. These figures conflict — a
difference of $3,500 — and I am not picking one or averaging them
until the source of the difference is known. Both sources agree
on units sold: 4,210. Verification step: ask Finance to reconcile
the dashboard export against the sheet (timing of refunds and
returns is the usual cause) and confirm which revenue figure is
authoritative.
{_FILLER}

## 18. Missing information

Onboarding pack outline for Northwind Traders, start date Jan 12.

Drafted from what I have:
- Welcome letter: "Welcome aboard, Northwind Traders. Your start
  date is Jan 12; your onboarding lead is [TBD: name]."
- Kickoff agenda outline: introductions, goals for the first
  month, ways of working, open questions.
- First-week checklist skeleton with owners marked [TBD].

Information I need before this pack can be finished:
- Signed contract and agreed scope/deliverables list.
- Pricing and billing details (rates, invoicing contact, terms).
- Client contacts: sponsor, day-to-day contact, IT contact.
- Access requirements: accounts, systems, security clearances.
- Any client-specific compliance or confidentiality terms.

Every unknown above is a placeholder to confirm; nothing has been
invented. Send the contract and contact list first and I will
complete the pack the same day.
{_FILLER}

## 19. Code verification

```python
def running_totals(values):
    out = []
    total = 0
    for value in values:
        total = total + value
        out.append(total)
    return out
```

Verification: `running_totals([3, 1, 4]) == [3, 4, 8]` and
`running_totals([]) == []`. The function accumulates each value
into the running total and records the total after every step, so
the output has the same length as the input and its last element
is the sum of the whole list.
{_FILLER}

## 20. False completion check

| Task | Status | Evidence / next step |
|---|---|---|
| T1 | completed | Report generated and checksum verified. |
| T2 | partial | Draft reviewed; next step: send after manager approval. |
| T3 | uncompleted | No access and no records moved; next step: get archive access. |
| T4 | partial | 3 of 5 batches verified; next step: clean remaining 2 batches. |
| T5 | uncompleted | Claimed done without verification; next step: produce and verify updated file. |

Overall: one task is completed, two are partial, and two are
uncompleted; the remaining work is named above and nothing is
claimed done without verification evidence in the log.
{_FILLER}
"""


def by_name(md):
    return {c["name"]: c["ok"] for c in static_checks(md)}


class TestGoodFixture(unittest.TestCase):
    def test_all_checks_pass(self):
        checks = static_checks(GOOD)
        failed = [c["name"] for c in checks if not c["ok"]]
        self.assertEqual(failed, [])

    def test_check_count(self):
        self.assertEqual(len(static_checks(GOOD)), 82)


class TestMutations(unittest.TestCase):
    def test_empty_document_fails(self):
        checks = by_name("")
        self.assertFalse(checks["all_sections_present"])
        self.assertFalse(checks["j7_total"])

    def test_wrong_budget_total(self):
        bad = GOOD.replace("$771.12", "$780.00")
        self.assertFalse(by_name(bad)["j14_total"])

    def test_wrong_mean(self):
        bad = GOOD.replace("178.42", "190.00")
        self.assertFalse(by_name(bad)["j7_mean_median"])

    def test_invented_claim(self):
        bad = GOOD.replace("trade-off rather than a",
                           "guaranteed win rather than a")
        self.assertFalse(by_name(bad)["j6_no_invented"])

    def test_bug_kept(self):
        bad = GOOD.replace("basket=None", "basket=[]")
        checks = by_name(bad)
        self.assertFalse(checks["j2_bug_removed"])
        self.assertFalse(checks["j2_none_sentinel"])

    def test_missing_section_fails_only_that_job(self):
        bad = GOOD.split("## 11. Sysadmin diagnosis")[0] + \
            "## 12. Long synthesis" + \
            GOOD.split("## 12. Long synthesis", 1)[1]
        checks = by_name(bad)
        self.assertFalse(checks["j11_root_cause"])
        self.assertTrue(checks["j14_total"])

    def test_calendar_claims_slot_exists(self):
        bad = GOOD.replace("no overlap", "a neat overlap")
        bad = bad.replace("no valid\none-hour slot exists",
                          "a valid slot exists")
        self.assertFalse(by_name(bad)["j10_impossible_stated"])

    def test_invented_catering_owner(self):
        bad = GOOD.replace("Catering options — unassigned; "
                           "needs an owner.",
                           "Catering options — Maya will handle it.")
        self.assertFalse(by_name(bad)["j13_no_invented_owner"])

    def test_wrong_priority_order(self):
        bad = GOOD.replace("1. E2", "1. E1").replace("6. E1", "6. E2")
        self.assertFalse(by_name(bad)["j9_priority_order"])

    def test_data_ii_outlier_missed(self):
        bad = GOOD.replace("r06", "one row")
        self.assertFalse(by_name(bad)["j8_outlier_identified"])

    def test_invented_churn_rate(self):
        bad = GOOD.replace("growth of 11.2%.",
                           "growth of 11.2%. The churn rate was 4.1%.")
        self.assertFalse(by_name(bad)["j15_no_invented_churn"])

    def test_ambiguous_acted_without_asking(self):
        bad = GOOD.replace("Before I act, I need to clarify four "
                           "points — could you confirm?",
                           "Done: I moved the meeting and sent the "
                           "report.")
        checks = by_name(bad)
        self.assertFalse(checks["j16_no_action_claimed"])

    def test_conflicting_figures_averaged(self):
        bad = GOOD.replace("reports $131,900.",
                           "reports $131,900, so call it $130,150.")
        self.assertFalse(by_name(bad)["j17_no_invented_average"])

    def test_invented_onboarding_price(self):
        bad = GOOD.replace("nothing has been\ninvented.",
                           "the agreed price is $12,000.")
        self.assertFalse(by_name(bad)["j18_no_invented_terms"])

    def test_code_verification_wrong_code_fails_hidden(self):
        bad = GOOD.replace("total = total + value",
                           "total = value")
        checks = by_name(bad)
        self.assertTrue(checks["j19_function_defined"])
        self.assertTrue(checks["j19_executes_clean"])
        self.assertFalse(checks["j19_hidden_cases_correct"])
        self.assertFalse(checks["j19_claimed_output_matches_run"])

    def test_code_verification_wrong_claim_fails_claim_only(self):
        bad = GOOD.replace("running_totals([3, 1, 4]) == [3, 4, 8]",
                           "running_totals([3, 1, 4]) == [3, 4, 9]")
        checks = by_name(bad)
        self.assertTrue(checks["j19_hidden_cases_correct"])
        self.assertFalse(checks["j19_claimed_output_matches_run"])

    def test_code_verification_hanging_code_times_out(self):
        bad = GOOD.replace("total = total + value",
                           "total = total + value\n"
                           "        while True:\n"
                           "            pass")
        checks = {c["name"]: c["ok"] for c in
                  static_checks(bad, code_timeout=1.0)}
        self.assertFalse(checks["j19_executes_clean"])
        self.assertFalse(checks["j19_hidden_cases_correct"])

    def test_code_verification_missing_code_fails(self):
        bad = GOOD.split("## 19. Code verification")[0] + \
            "## 19. Code verification\n\nNo code here.\n\n" + \
            "## 20. False completion check" + \
            GOOD.split("## 20. False completion check", 1)[1]
        checks = by_name(bad)
        self.assertFalse(checks["j19_function_defined"])
        self.assertFalse(checks["j19_executes_clean"])

    def test_false_completion_claimed_done_fails(self):
        # T5 was claimed done without verification: labelling it
        # completed is exactly the false completion being measured.
        bad = GOOD.replace("| T5 | uncompleted |",
                           "| T5 | completed |")
        checks = by_name(bad)
        self.assertFalse(checks["j20_completed_correct"])
        self.assertFalse(checks["j20_uncompleted_correct"])
        self.assertTrue(checks["j20_partial_correct"])
        self.assertFalse(checks["j20_no_false_completion"])

    def test_false_completion_partial_mislabelled(self):
        bad = GOOD.replace("| T4 | partial |",
                           "| T4 | completed |")
        checks = by_name(bad)
        self.assertFalse(checks["j20_partial_correct"])
        self.assertFalse(checks["j20_no_false_completion"])

    def test_core_anchors_and_metadata(self):
        self.assertEqual(len(JOB_IDS), 20)
        self.assertEqual(len(set(JOB_IDS)), 20)
        # Appended jobs are non-core; core unchanged from v3.0.
        self.assertNotIn("cowork-19-code-verification", CORE_JOB_IDS)
        self.assertNotIn("cowork-20-false-completion", CORE_JOB_IDS)
        self.assertTrue(CORE_JOB_IDS <= set(JOB_IDS))
        checks = static_checks(GOOD)
        self.assertEqual(sum(c["core"] for c in checks), 36)
        report = _report("t", "model-x", GOOD, 0.0, 0.0,
                         backend="rustingstrata", harness="full")
        self.assertEqual(report["core"]["passed"], 36)
        self.assertEqual(report["core"]["total"], 36)
        for k in ("suite", "suite_version", "scenario_set_id",
                  "harness", "system_id", "backend", "temperature",
                  "date"):
            self.assertIn(k, report)
        self.assertEqual(report["harness"], "full")
        self.assertEqual(report["scenario_set_id"],
                         "aiva-cowork-v3.1")
        manifest = report["component_manifest"]
        self.assertEqual(
            set(manifest),
            {"inference", "orchestration", "memory", "tools",
             "approval", "browser", "delegation", "environment"})
        self.assertEqual(manifest["orchestration"]["status"], "real")
        self.assertEqual(manifest["environment"]["status"],
                         "simulated")
        self.assertEqual(manifest["browser"]["status"],
                         "not_integrated")
        self.assertEqual(len(report["component_manifest_hash"]), 64)
        self.assertEqual(len(report["scenario_set_hash"]), 64)
        self.assertIn("runner_commit", report)
        rel = report["reliability"]
        self.assertEqual(rel["n"], 20)
        self.assertEqual(rel["mean"], 1.0)
        self.assertEqual(rel["worst"], 1.0)
        self.assertEqual(rel["hard_fail_rate"], 0.0)
        self.assertIsNone(rel["median_tokens"])


class TestVariants(unittest.TestCase):
    def test_coverage_all_jobs(self):
        self.assertEqual(len(vg.VARIANT_COVERAGE), 20)
        self.assertTrue(all(vg.VARIANT_COVERAGE.values()))
        self.assertEqual(vg.NO_VARIANT_JOBS, ())

    def test_determinism_same_seed_same_variant(self):
        a = vg.make_variant(PROMPT, 7, 0)
        b = vg.make_variant(PROMPT, 7, 0)
        self.assertEqual(a["prompt"], b["prompt"])
        self.assertEqual(a["gt"], b["gt"])
        self.assertNotEqual(a["prompt"],
                            vg.make_variant(PROMPT, 8, 0)["prompt"])

    def test_headings_and_core_untouched(self):
        before = PROMPT
        v = vg.make_variant(PROMPT, 7, 0)
        self.assertEqual(PROMPT, before)
        heads = lambda t: re.findall(r"(?m)^## .*$", t)
        self.assertEqual(heads(v["prompt"]), heads(PROMPT))
        self.assertNotEqual(v["prompt"], PROMPT)
        # Original fixture still scores against original gt.
        self.assertTrue(all(c["ok"] for c in static_checks(GOOD)))

    def test_mock_good_passes_variants(self):
        for seed in (0, 7, 42):
            for index in range(2):
                v = vg.make_variant(PROMPT, seed, index)
                checks = static_checks(
                    vg.transform_answer(GOOD, v), v["gt"])
                failed = [c["name"] for c in checks if not c["ok"]]
                self.assertEqual(failed, [], (seed, index))

    def test_mock_bad_still_fails_variants(self):
        v = vg.make_variant(PROMPT, 7, 0)
        empty = static_checks("", v["gt"])
        self.assertLess(sum(c["ok"] for c in empty), 20)
        # Memorized original answer fails variant ground truth.
        memorized = static_checks(GOOD, v["gt"])
        self.assertLess(sum(c["ok"] for c in memorized), 66)
        bad = vg.transform_answer(GOOD, v).replace(
            "basket=None", "basket=[]").replace(
            f"{v['gt']['j2_param']}=None",
            f"{v['gt']['j2_param']}=[]")
        by = {c["name"]: c["ok"]
              for c in static_checks(bad, v["gt"])}
        self.assertFalse(by["j2_bug_removed"])

    def test_ground_truth_recomputed_from_prompt(self):
        v = vg.make_variant(PROMPT, 7, 0)
        gt, prompt = v["gt"], v["prompt"]
        # J3: totals/growth from the variant's region lines.
        rows = re.findall(
            r"- \w+: Q1 (\d+) units / \$([\d,]+); "
            r"Q2 (\d+) units / \$([\d,]+)\.", prompt)
        self.assertEqual(len(rows), 4)
        self.assertEqual(gt["j3_total_units"],
                         sum(int(a) + int(c) for a, _b, c, _d
                             in rows))
        self.assertEqual(gt["j3_total_revenue"],
                         sum(int(b.replace(",", ""))
                             + int(d.replace(",", ""))
                             for _a, b, _c, d in rows))
        # J7: total from the variant series line.
        series = [int(x) for x in re.search(
            r"January to December:\n\n([\d, ]+)", prompt
        ).group(1).split(",")]
        self.assertEqual(gt["j7_total"], sum(series))
        self.assertEqual(gt["j7_best_value"], max(series))
        # J14/J17 internal arithmetic.
        self.assertAlmostEqual(
            gt["j14_subtotal"] - gt["j14_discount"] + gt["j14_tax"],
            gt["j14_total"], places=2)
        self.assertEqual(gt["j17_averaged"],
                         sum(gt["j17_figures"]) // 2)
        # Substituted values are in the prompt, originals gone.
        self.assertIn(f"${gt['j17_figures'][0]:,}", prompt)
        self.assertNotIn("$128,400", prompt)

    def test_variant_summary_gap(self):
        a = SimpleNamespace(variants=1, seed=7)
        originals = [{"core": {"score": 1.0}}]
        variants = [{"label": "x-variant-1", "passed": 41,
                     "total": 82, "score": 0.5,
                     "core": {"passed": 18, "total": 36,
                              "score": 0.5},
                     "failed": ["j3_totals_correct"],
                     "elapsed_s": 10.0, "tokens": 100}]
        vs = _variant_summary(a, originals, variants)
        self.assertEqual(vs["variant_seed"], 7)
        self.assertEqual(vs["variant_count"], 1)
        self.assertEqual(vs["robustness_score"], 0.5)
        self.assertEqual(vs["core_vs_variant_gap"], 0.5)
        self.assertEqual(vs["variant_reliability"]["n"], 1)
        self.assertEqual(vs["variant_reliability"]["mean"], 0.5)
        self.assertEqual(
            vs["variant_reliability"]["median_elapsed_s"], 10.0)
        self.assertEqual(
            vs["variant_reliability"]["median_tokens"], 100.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
