# 🤖 Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Give Aidon one goal in plain language — in the browser, on WhatsApp or Slack, or on the command line — and it works out the workflow itself: it interviews you if it needs to, researches, plans the work as a dependency graph, runs it in a sandbox, verifies the results by code, asks you to approve before anything goes live, and remembers what it learned so the next similar goal is cheaper and faster.

Aidon was built for the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) to solve a simple problem: many people want to use AI for complex tasks but don't know how to write effective prompts or guide an agent through the necessary steps. Instead of asking the human to supply the workflow, Aidon derives it, builds the capabilities it needs along the way, and validates its own work.

There is no central Aidon-hosted service. You run the app and its WebUI on your own computer or server; local model, memory, and sandbox options keep their data on that machine. If you choose Modal for remote execution, the configured sandbox workdir is sent to Modal, and integrations such as Fish Audio, Gmail, or Slack send the data those features need to their providers. API keys stay in your local Aidon configuration, outside the repository.

> Aidon is experimental and under active development — not every planned agentic capability is implemented yet.

---

## How it works

The core loop lives in `src/agentic/loop.py` (`GoalRunner`), which is assembled from mixins for planning, plan execution, tool dispatch, capability interviews, run support, and run finalization. From a goal to completion, the flow is:

1. **Intake and startup.** A goal arrives from the WebUI, WhatsApp, Slack, or the CLI. `src/system/main.py` loads configuration from `$AIDON_HOME/.env` (`src/system/config.py`), then `src/system/runtime.py` builds the pieces the run needs: a lazily-constructed memory store, a governor, a sandbox, a model client, an approval gate, and a web researcher. The goal is handed to `GoalRunner`.

2. **Mode selection.** Plan mode is the default. **Ask mode** runs a guided interview (`src/agentic/interview.py`) that turns chat answers into a verified spec; the interview can prefill from memory and from related previous goals, and it records its exchanges. An attached spec sheet can supply the requirements instead — it is parsed into a `Spec` (`src/agentic/spec.py`), verified, and rendered back as a Markdown sheet. **Execute mode** runs straight through without an interview.

3. **Recall.** Before planning, Aidon does hybrid recall over past episodes and knowledge (`src/memory/memory.py`), producing memory context and query variants, plus a note of failure lessons from earlier runs. Facts are only carried forward if a source excerpt actually contains them.

4. **Research.** A researcher (`src/agentic/research.py`) fetches and reads sources — web search (Tavily or SearXNG) and YouTube — subject to an allowlist, grants, and a cache, and can run in a deeper research mode. Research can trigger a replan (`_research_and_replan`) so the plan is built on sourced facts rather than model assertions.

5. **Plan.** The planner produces steps with deliverables and acceptance criteria, represented as a **directed acyclic graph** (`src/agentic/dag.py`) rather than a loose list: nodes carry dependencies, deliverables, and criteria, and the graph is validated, topologically ordered, and converted into plan steps. Only *trusted* skills enter plan prompts. Compact routing and ranking decisions — intent routing and workflow selection — are handled by the Clef 9B decision model.

6. **Sandbox execution.** The DAG executor (`src/agentic/dag_executor.py`) runs nodes in dependency order, optionally in parallel, writing checkpoints so a crashed run can resume. Commands go through the sandbox (`src/capabilities/sandbox.py`) into an isolated workdir — Modal Sandbox, Docker, a local subprocess with bubblewrap, or a VM over SSH — with memory, process, file-size, and CPU-time limits and network access controlled per run. Tool calls are dispatched through the sandbox tool registry (`src/capabilities/tools.py`).

7. **Verify.** Verification is by code, not assertion (`src/agentic/verify.py`): deliverables are resolved in the workdir, files are read and their text extracted (including PDF, Office, and binary formats), and criteria are checked — including budget/currency totals and requested exact content. An optional model verifier can give a second opinion; it is off by default.

8. **Repair.** Only failed steps are repaired, at most 3 attempts, with a bounded number of plan repairs.

9. **Approve (you).** Before any live action, the approval gate (`src/interface/approval.py`) presents a single decision card. It fails closed on timeout, and approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.

10. **Live.** Only what you approved is executed live, verified again, and rolled back on failure (with versioned writes tracking file changes).

11. **Learn.** The DAG is persisted to the DAG library (`src/agentic/dag_store.py`), new tools and skills are adopted into the library, and the run's records are written to memory. The next similar goal recalls and adapts the saved workflow instead of re-planning from scratch, saving tokens and calls.

Throughout, a **governor** (`src/agentic/governor.py`) enforces file-based caps on model calls, tokens, and learns per conversation, failing closed, and recall budgets keep memory work in check.

---

## Installation and setup

**What you need**

- Python 3.12+ (developed on Ubuntu 22.04; NVIDIA acceleration is supported)
- A model endpoint and API key for the main agentic model (Muse Spark Open, via the Baseten API)
- Docker, if you want to run in the Docker sandbox backend
- A Modal account, if you want the remote Modal sandbox
- Optional: local Ollama serving Llama 3.2