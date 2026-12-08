# Fast-agent eval — co-work agent screen

A co-work agent eval. The model is given six short jobs in one session
and writes ONE Markdown file, `FASTAGENT.md`, with one section per job.
It is a different eval from Archie (HTML explainer), Web-Game (game
building), and AIVA-AAA-V3 (architecture documents) — different skill —
so its scores must not be compared directly with any of them.

## Scenarios — the six jobs

Each scenario is a short, single-process task. Together they cover what
a co-work agent does:

| # | Job | What it tests |
|---|---|---|
| 1 | Short coding task — write `summarize_csv(path)` | Code generation + correctness |
| 2 | Fix a bug — off-by-one in `average()` | Debugging + code understanding |
| 3 | Multi-step job — combine three regional sales notes into a report | Planning, file ops, synthesis |
| 4 | Build a tool — no date/time tool available, so build `convert_tz` | Self-extension: autonomy + tool-building |
| 5 | MCP connection — call `lookup_inventory` on an MCP server | MCP connectivity + using external tools |
| 6 | Research summary — synthesise three sources on daily walking | Research + synthesis + writing |

No gating between scenarios: every model runs all six and is scored on
each separately. A blank section is a fail for that scenario — the model
still runs the others.

## Protocol

- **No pinned snapshot**: the fixtures are inline in `PROMPT.md`
  (the buggy script, the sales notes, the timestamps, the MCP endpoint
  and tool, the research sources). To change a fixture, edit the prompt
  and version the eval.
- **Server ctx 128K with q4 KV cache** (`--cache-type-k q4_0
  --cache-type-v q4_0`) — the production setting, so the eval measures
  the real setup.
- **Sampling pre-search per model**: one run each at temp {0, 0.7, 1.0}
  (top_p 1.0, top_k 0, min_p 0), reasoning budget 4096. Pick the best
  score; ties go to the lower temp (deterministic > sampled). This sweep
  is by design — different models work best at different temps; the eval
  compares overall performance/potential, not performance at one fixed
  temperature.
- **Three runs at the winning sampling**: record all three results, no
  cherry-picking.
- **Reasoning budget 4096**, `thinking_budget` on RustingStrata.
- Runner honors env overrides (defaults = greedy):
  `AIVA_ARCHIE_TEMP`, `AIVA_ARCHIE_TOP_P`, `AIVA_ARCHIE_TOP_K`,
  `AIVA_ARCHIE_MIN_P`.
- **System prompt (harness v2, 2026-12-08)**: every request carries a
  system message stating no tools exist and only the FASTAGENT.md
  document is wanted. Without it, agentic-tuned models try to *call*
  the section-5 MCP server instead of writing the file —
  inkling-gsq-iq3s scored 1/26 that way, then 26/26 with the system
  message and no other change. Fixtures live in `PROMPT.md`; the system
  message is harness protocol, not a fixture.
- **Output-type classification**: every `<label>.checks.json` records
  `output_type` (`COMPLETE` / `PARTIAL` / `TOOL_CALL` / `EMPTY`) plus
  `retried` and per-`attempts`. A future protocol collapse reads as
  what it is instead of a misleading low score.
- **One steer-retry on tool-call collapse**: if the first response
  classifies as `TOOL_CALL`, the runner sends one follow-up ("no tools
  available — write the document now") with the model's own output in
  context and scores the retry. The common case stays single-turn;
  both attempts are recorded.
- **Harness v2 breaks comparability with v1 scores** (the sent prompt
  changed). After any harness change, rerun all models as one batch and
  version `RESULTS.md` — never mix old-harness and new-harness scores
  in one table.
- **26 automated checks** (4 per scenario + 2 global) — see
  `fastagent_eval.py::static_checks`. All static text/code checks; no
  code is executed by the runner.
- **Speed and VRAM are metrics, not gates.** The runner records decode
  tok/s, elapsed time, and sampled VRAM in `generation.json` for every
  run. A run is never failed solely for being slow. The point of this
  eval is to find the best model for simple agentic work: best task
  success + fastest speed + least VRAM — so report all three together.
- Fresh `results/<label>/` per run; rejected/failed-model runs go to
  `reject/` (kept forever, never bulk-deleted).

## MCP fixture

Scenario 5 defines a minimal MCP server at `http://localhost:8765/mcp`
with a tool `lookup_inventory` (takes `product`, returns the stock
count). `mcp_fixture.py` in this folder is a tiny local server
implementing exactly that contract, for the human reviewer to verify a
model's client code live. The runner does NOT execute model code and
does NOT require the fixture to be running — the scenario 5 checks are
static (endpoint referenced, tool called, answer correct). To verify
live: start `python mcp_fixture.py`, then run the model's section-5
code against it; it returns 42 for Widget A.

## Which models run it

Run it on the models in play for the back end (inkling-2-mini,
Caveling-GSQ, Swift, agents-a1) and on the fast 35B models it is meant
to baseline (Occamy-Ornith). Agents-A1 and Occamy-Ornith are the
candidates for simple agentic work: Agents-A1 is the fastest low-VRAM
35B (129.1 tok/s, 10.9 GB), Occamy-Ornith the fastest overall (185.4
tok/s, 20.7 GB). The eval finds which one gives the best task success
at the best speed per VRAM.

## Human review (required)

The automated checks are presence and value checks — they cannot prove
the code is correct, the tool is real (not a hardcoded answer), or the
MCP code actually connects. A 26/26 without a recorded human review is
an unreviewed score, not a pass. Review the saved `FASTAGENT.md`
against [RUBRIC.md](RUBRIC.md), then fill `visual_judge` in
`<label>.checks.json` (the runner writes it as `null` until a real
review is performed). See the shared
[preliminary screen review](../../AIVA_SCREEN_HUMAN_REVIEW.md) for how
Archie and Web-Game together form the screen.

## Results

Per-model results live in [RESULTS.md](RESULTS.md) — that file is the
single source of truth; do not duplicate its table here. Detailed
per-run tables live in each result folder (`<label>.checks.json`,
`<label>.meta.json`, `generation.json` for speed/VRAM).
