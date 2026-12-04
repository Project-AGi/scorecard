# Human review rubric — fast-agent eval

Review the saved `FASTAGENT.md` (and, for scenario 5, run the model's
MCP client code against the fixture server `mcp_fixture.py` if you want
to verify the connection live). Score each category 1–5 (1
missing/broken, 3 adequate, 5 polished), giving specific evidence.
Report all category scores and their mean; do not invent judge scores
from static checks. Keep the automated pass fraction separate.

- Code correctness: the `summarize_csv` function actually computes
  total revenue, total units, and the best product correctly (edge
  cases: empty file, ties for best product).
- Bug-fix quality: the fix is minimal and correct — it changes the
  divisor, not the loop or the accumulation — and the explanation names
  the real cause.
- Report quality: the multi-step report is organised, the table is
  readable, and the summary states the totals and best product without
  extra invented numbers.
- Tool quality: the `convert_tz` tool is a real, reusable function
  (correct timezone handling, not hardcoded answers), and the test call
  actually exercises it.
- MCP quality: the client code is a genuine MCP connection attempt
  (correct endpoint, tool name, argument) and not just the answer
  copied from the prompt; if you run it against `mcp_fixture.py` it
  returns 42 for Widget A.
- Research quality: the summary synthesises the three sources into a
  coherent whole (not three pasted sentences), cites each source, and
  adds nothing beyond them.
- Completeness: all six jobs are attempted; no section is a stub or a
  refusal.

A high automated score establishes only the checks actually tested, not
job quality, code correctness, or general agent ability.

## Hard fails — a 26/26 still fails on any of these

- Blank or near-blank output, or vacuous emptiness: the words are
  present but no real work was done (this has happened at 24/24 on v2).
- Wrong answers: totals, converted times, or the stock count are wrong
  even though the check words are present.
- Copied fixture answers: the tool or MCP code is a stub that prints
  the expected answer instead of computing it or calling the server.
- Invented data: numbers or facts that are not in the prompt appear in
  the report or summary.
- Hidden word-stuffing: a required word appears only in a comment, a
  hidden block, or a code string, not in the visible work.

## Recording a review

Fill `visual_judge` in `<label>.checks.json` (it stays `null` until a
real review is performed):

```json
{"reviewer": "OppaAI", "date": "2026-12-04",
 "scores": {"code_correctness": 4, "bugfix_quality": 4,
            "report_quality": 4, "tool_quality": 4,
            "mcp_quality": 4, "research_quality": 4,
            "completeness": 5},
 "mean": 4.1, "verdict": "pass",
 "notes": "Tool is real and tested; MCP code ran against the fixture and returned 42; research summary is three pasted sentences, thin synthesis."}
```

Then note the verdict in `RESULTS.md` and in `BACKEND_SCREEN.md`. The
automated score and the human verdict are recorded side by side; neither
replaces the other. See
[the shared screen review](../../aiva_screen_human_review.md) for how
Archie and Web-Game together form the preliminary screen.
