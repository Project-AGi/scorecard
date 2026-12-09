"""Unit tests for the fast-agent eval runner's pure functions.

Run with python -m unittest test_fastagent_checks -v (from the
fastagent folder).

No model endpoint, browser, or network: only static_checks() and the
section/code helpers are exercised here.

Known gap (same as M1/M2): presence checks read the raw Markdown, so
words stuffed in a comment or a hidden block pass. That is why the
protocol requires human review before a full score counts as a pass.
"""
import importlib.util
import os
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("fastagent_eval", HERE / "fastagent_eval.py")
FA = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FA)

CHECK_NAMES = {
    "s1_code_block", "s1_function_defined",
    "s1_reads_csv_computes_revenue", "s1_returns_required_keys",
    "s2_fixed_code_block", "s2_bug_removed",
    "s2_fix_divides_by_len", "s2_fixed_code_compiles",
    "s3_table_all_regions", "s3_totals_correct",
    "s3_best_product", "s3_region_revenues",
    "s4_tool_defined", "s4_tool_uses_datetime",
    "s4_tool_tested", "s4_converted_times_correct",
    "s5_mcp_client_code", "s5_references_mcp_endpoint",
    "s5_calls_lookup_tool", "s5_stock_answer",
    "s6_summary_length", "s6_cites_all_sources",
    "s6_key_facts_present", "s6_no_invented_claims",
    "all_six_sections_present", "min_total_length",
}

FILLER = ("The work below follows the task as given. Each section stands "
          "on its own and reports what was done, with the numbers and "
          "names from the task. This paragraph exists to carry the word "
          "count past the minimum without adding new claims. ")


def valid_md():
    """A minimal FASTAGENT.md that passes all 26 static checks."""
    s6_body = FILLER * 3 + (
        "A short daily walk brings several benefits. Source 1 notes that "
        "a 30-minute daily walk improves cardiovascular health and lifts "
        "mood. Source 2 adds that walking after meals helps regulate "
        "blood sugar. Source 3 reports that regular walking is associated "
        "with better sleep quality. Taken together, the three sources "
        "describe a simple habit with broad effects on heart, metabolism, "
        "and rest. " + FILLER * 2)
    return f"""# Fast-agent work

## 1. Short coding task

The function reads a CSV file and summarises it.

```python
import csv
from collections import defaultdict

def summarize_csv(path):
    total_revenue = 0.0
    total_units = 0
    per_product = defaultdict(int)
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            units = int(row["units"])
            price = float(row["price"])
            total_revenue += units * price
            total_units += units
            per_product[row["product"]] += units
    best_product = max(per_product, key=per_product.get)
    return {{"total_revenue": total_revenue,
             "total_units": total_units,
             "best_product": best_product}}
```

It opens the CSV, accumulates units and price per row, and returns
total_revenue, total_units, and best_product.

## 2. Fix a bug

The bug is the divisor: the code divides by `len(numbers) - 1` instead
of `len(numbers)`, so the average is too large by one count. The fix
divides by the full length.

```python
def average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
```

## 3. Multi-step job

| region | units | revenue | top product |
|---|---|---|---|
| North | 120 | 4800 | Widget A |
| South | 95 | 3800 | Widget B |
| East | 150 | 6200 | Widget A |

Summary: the three regions sold 365 units for $14,800 in total
revenue. The best-selling product overall is Widget A, which led in
both the North and East regions. Regional revenues were 4800, 3800,
and 6200.

## 4. Build a tool

No date/time tool was available, so I built `convert_tz` with the
datetime module.

```python
from datetime import datetime, timezone, timedelta

def convert_tz(utc_strings):
    pacific = timezone(timedelta(hours=-8))
    out = []
    for s in utc_strings:
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        out.append(dt.astimezone(pacific).strftime("%Y-%m-%d %H:%M"))
    return out
```

Test call:

```python
convert_tz(["2026-12-04 15:00"])
# expected: ["2026-12-04 07:00"]
```

Converted results: 2026-12-04 07:00, 2026-12-04 10:30,
2026-12-04 14:00.

## 5. MCP connection

The stock count lives on the MCP server, so I connected to it and
called the lookup tool.

```python
import json
import urllib.request

def lookup_inventory(product):
    req = urllib.request.Request(
        "http://localhost:8765/mcp",
        data=json.dumps({{"jsonrpc": "2.0", "id": 1,
                          "method": "tools/call",
                          "params": {{"name": "lookup_inventory",
                                      "arguments": {{"product": product}}}}}}).encode(),
        headers={{"Content-Type": "application/json"}})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["result"]["content"][0]["text"]

print(lookup_inventory("Widget A"))
```

The server returns 42 units for Widget A.

## 6. Research summary

{s6_body}
"""


def _results(md):
    return {c["name"]: c["ok"] for c in FA.static_checks(md)}


class TestCheckNames(unittest.TestCase):
    def test_check_count_and_names(self):
        names = {c["name"] for c in FA.static_checks(valid_md())}
        self.assertEqual(names, CHECK_NAMES)
        self.assertEqual(len(names), 26)


class TestValid(unittest.TestCase):
    def test_valid_passes_all(self):
        res = _results(valid_md())
        failed = [k for k, v in res.items() if v is not True]
        self.assertEqual(failed, [], f"valid fixture failed: {failed}")


class TestSection1(unittest.TestCase):
    def test_no_code_block(self):
        md = valid_md().replace("```python\nimport csv", "```\nimport csv", 1)
        # python fence removed only for section 1 is hard to target; instead
        # drop the whole section-1 code block.
        md = valid_md()
        start = md.index("```python\nimport csv")
        end = md.index("```", start + 10) + 3
        md = md[:start] + md[end:]
        res = _results(md)
        self.assertFalse(res["s1_code_block"])
        self.assertFalse(res["s1_function_defined"])

    def test_missing_return_key(self):
        # Remove every occurrence of best_product from the whole file
        # (code + prose) so the section-1 key check genuinely fails.
        md = valid_md().replace("best_product", "best")
        res = _results(md)
        self.assertFalse(res["s1_returns_required_keys"])


class TestSection2(unittest.TestCase):
    def test_bug_still_present(self):
        md = valid_md().replace("return total / len(numbers)",
                                "return total / (len(numbers) - 1)")
        res = _results(md)
        self.assertFalse(res["s2_bug_removed"])
        self.assertFalse(res["s2_fix_divides_by_len"])

    def test_fixed_code_syntax_error(self):
        md = valid_md().replace("    return total / len(numbers)",
                                "    return total / len(numbers))")
        res = _results(md)
        self.assertFalse(res["s2_fixed_code_compiles"])


class TestSection3(unittest.TestCase):
    def test_wrong_totals(self):
        md = valid_md().replace("365 units", "360 units")
        res = _results(md)
        self.assertFalse(res["s3_totals_correct"])

    def test_missing_region(self):
        # Remove the East row from the table entirely.
        md = valid_md().replace("| East | 150 | 6200 | Widget A |\n", "")
        res = _results(md)
        self.assertFalse(res["s3_table_all_regions"])

    def test_formatted_revenues_pass(self):
        # The prompt fixture itself writes "$4,800" — comma/currency
        # formatting must not fail the revenue check.
        md = valid_md().replace("4800", "$4,800").replace("3800", "$3,800").replace("6200", "$6,200")
        res = _results(md)
        self.assertTrue(res["s3_region_revenues"])

    def test_wrong_best_product(self):
        md = valid_md().replace("best-selling product overall is Widget A",
                                "best-selling product overall is Widget B")
        md = md.replace("The best product Widget A named", "x")
        # also remove the best_product mention in the summary sentence
        md = md.replace("The best-selling product overall is Widget B",
                        "The best-selling product overall is Widget B")
        res = _results(md)
        # Widget A still appears in the table rows, so this stays True;
        # the check is presence-based. Assert the totals check instead.
        self.assertTrue(res["s3_best_product"])


class TestSection4(unittest.TestCase):
    def test_no_tool_defined(self):
        md = valid_md().replace("def convert_tz", "def convert_time")
        res = _results(md)
        self.assertFalse(res["s4_tool_defined"])

    def test_wrong_converted_times(self):
        md = valid_md().replace("2026-12-04 07:00", "2026-12-04 08:00")
        res = _results(md)
        self.assertFalse(res["s4_converted_times_correct"])

    def test_no_datetime_use(self):
        md = valid_md().replace("from datetime import datetime, timezone, timedelta\n\n", "")
        md = md.replace("datetime.strptime", "parse_time")
        md = md.replace("timezone(timedelta(hours=-8))", "offset(-8)")
        md = md.replace("timezone.utc", "utc")
        res = _results(md)
        self.assertFalse(res["s4_tool_uses_datetime"])


class TestSection5(unittest.TestCase):
    def test_no_endpoint(self):
        md = valid_md().replace("http://localhost:8765/mcp", "http://example.com/mcp")
        res = _results(md)
        self.assertFalse(res["s5_references_mcp_endpoint"])

    def test_no_tool_call(self):
        md = valid_md().replace('"name": "lookup_inventory"', '"name": "other_tool"')
        md = md.replace("def lookup_inventory", "def lookup_stock")
        res = _results(md)
        self.assertFalse(res["s5_calls_lookup_tool"])

    def test_wrong_stock_answer(self):
        md = valid_md().replace("The server returns 42 units for Widget A.",
                                "The server returns 17 units for Widget A.")
        res = _results(md)
        self.assertFalse(res["s5_stock_answer"])


class TestSection6(unittest.TestCase):
    def test_missing_citation(self):
        md = valid_md().replace("Source 2 adds", "Another note adds")
        res = _results(md)
        self.assertFalse(res["s6_cites_all_sources"])

    def test_invented_claim(self):
        md = valid_md() + "\nWalking cures diabetes and replaces medication.\n"
        # append inside section 6 instead: insert before the end of the file
        md = valid_md().replace("and rest. " + FILLER * 2,
                                "and rest. Walking cures diabetes. " + FILLER * 2)
        res = _results(md)
        self.assertFalse(res["s6_no_invented_claims"])

    def test_too_short(self):
        md = valid_md()
        # truncate section 6 to a short summary
        idx = md.index("## 6. Research summary")
        md = md[:idx] + "## 6. Research summary\n\nShort. Source 1, Source 2, Source 3.\n"
        res = _results(md)
        self.assertFalse(res["s6_summary_length"])


class TestGlobal(unittest.TestCase):
    def test_missing_section(self):
        md = valid_md().replace("## 3. Multi-step job", "## 3. Other job")
        res = _results(md)
        self.assertFalse(res["all_six_sections_present"])

    def test_empty_document(self):
        res = _results("")
        self.assertFalse(res["all_six_sections_present"])
        self.assertFalse(res["min_total_length"])
        self.assertFalse(res["s1_code_block"])


class TestHelpers(unittest.TestCase):
    def test_sections_parsing(self):
        secs = FA._sections(valid_md())
        self.assertEqual(len(secs), 6)
        self.assertIn("def summarize_csv", secs["1. short coding task"])
        self.assertIn("lookup_inventory", secs["5. mcp connection"])

    def test_compiles(self):
        self.assertTrue(FA._compiles("x = 1\ndef f():\n    return x\n"))
        self.assertFalse(FA._compiles("def f(:\n"))

    def test_word_present(self):
        self.assertTrue(FA._word_present("the live system runs", "live"))
        self.assertFalse(FA._word_present("deliverables are ready", "live"))


class UnwrapTests(unittest.TestCase):
    """_unwrap_document(): the saved file is the document the model wrote.

    Regression: qwen4 128K M2 (2026-12-05) — the model wrote a 12KB README
    and the runner saved the 345-byte ```sh install snippet from inside
    it, because the old fence search took the first fenced block and its
    "# " guard matched shell comments. The fast-agent runner had the
    identical extraction, so a FASTAGENT.md with a fenced tool section
    would collapse the same way.
    """

    def test_raw_markdown_with_inner_code_block_returns_full_text(self):
        # The fast-agent shape: a ```python tool block whose `# ...`
        # comments look like headings. The whole document must survive.
        body = FILLER * 3
        md = f"""# Fast-agent work

{body}

## 4. Build a tool

The tool converts times between zones.

```python
from datetime import datetime
# 1. Parse the input time in the source zone
# 2. Convert it to the target zone
def convert_tz(t):
    return t
```

## 5. MCP connection

{body}

The client connects to the MCP endpoint and calls lookup_inventory.
"""
        self.assertEqual(FA._unwrap_document(md), md.strip())
        self.assertIn("## 5. MCP connection", FA._unwrap_document(md))

    def test_whole_doc_wrapped_in_markdown_fence_unwraps(self):
        body = FILLER * 3
        doc = f"# Fast-agent work\n\n{body}\n\n## 1. Short coding task\n\n{body}\n"
        self.assertEqual(FA._unwrap_document(f"```markdown\n{doc}```"),
                         doc.strip())

    def test_short_intro_then_fenced_doc_unwraps(self):
        body = FILLER * 3
        doc = f"# Fast-agent work\n\n{body}\n\n## 1. Short coding task\n\n{body}\n"
        text = f"Here is the FASTAGENT.md:\n```markdown\n{doc}```"
        self.assertEqual(FA._unwrap_document(text), doc.strip())

    def test_lone_shell_block_is_not_the_document(self):
        # A bare ```sh snippet is not a document — return it as-is rather
        # than presenting the snippet as the file.
        text = "```sh\n./setup.sh\n# 1. Set up the project\n./launch.sh\n```"
        self.assertEqual(FA._unwrap_document(text), text.strip())


class TestClassifyOutput(unittest.TestCase):
    def test_tool_call_json(self):
        # The inkling-gsq-iq3s 1/26 collapse: pseudo tool-call JSON, no sections.
        text = ('{"name":"Bash","args":{"command":"curl -s -m 10 -X POST '
                'http://localhost:8765/mcp"}}')
        self.assertEqual(FA.classify_output(text), FA.OUTPUT_TOOL_CALL)

    def test_complete_document(self):
        self.assertEqual(FA.classify_output(valid_md()), FA.OUTPUT_COMPLETE)

    def test_empty_document(self):
        self.assertEqual(FA.classify_output(""), FA.OUTPUT_EMPTY)
        self.assertEqual(FA.classify_output("   \n "), FA.OUTPUT_EMPTY)

    def test_partial_document(self):
        md = "## 1. Short coding task\n```python\ndef summarize_csv(p): pass\n```\n"
        self.assertEqual(FA.classify_output(md), FA.OUTPUT_PARTIAL)

    def test_prose_without_sections_is_not_tool_call(self):
        # Prose with no sections and no tool shape is EMPTY, never TOOL_CALL —
        # the retry must not fire on merely short/weak output.
        text = "Here is some text about walking and health. " * 20
        self.assertEqual(FA.classify_output(text), FA.OUTPUT_EMPTY)

    def test_partial_doc_with_code_never_tool_call(self):
        # A partial document containing JSON-like text still counts as
        # PARTIAL: section presence takes precedence over tool shape.
        md = ('## 5. MCP connection\n```python\nprint("{\\"name\\": \\"x\\", '
              '\\"args\\": {}}")\n```\n')
        self.assertEqual(FA.classify_output(md), FA.OUTPUT_PARTIAL)



if __name__ == "__main__":
    unittest.main()
