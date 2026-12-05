# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon takes one goal from you in plain language — "plan a dinner for two", "research this market and write it up" — and then does the rest: it works out the workflow, builds and tests the tools it needs, runs the work in a sandbox, checks the results by code, asks you for approval before anything goes live, and remembers the workflow so the next similar goal starts further along.

---

## What Aidon is

Most people who want AI to handle a complex task end up having to write the workflow themselves: good prompts, ordering, checkpoints, acceptance criteria. Aidon's premise is that the agent should work that out from the goal itself, using as little time and tokens as it can.

You state a goal. Aidon chooses a mode (it will interview you if details are missing), researches and recalls what it knows, plans the work as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria, executes it in a sandbox, verifies the outputs by code rather than by assertion, presents a single approval card before any live action, runs only what you approved, and then persists the DAG and any new skills so a similar goal later can be reused and adapted instead of re-planned.

A few practical notes about what you are installing:

- Aidon is **experimental** and was built in ten days (October 26 – November 4, 2026) for the Meta Global AI Developer Hackathon. Not every planned agentic capability is implemented yet.
- It targets **Python 3.12+** on **Ubuntu 22.04**, with NVIDIA acceleration where local models are used.
- There is **no central Aidon-hosted service**. You run the app and the WebUI on your own computer or server; your keys live in your local Aidon configuration, outside the repository. If you pick Modal for the sandbox, the configured sandbox workdir is sent to Modal for remote execution, and integrations such as Fish Audio, Gmail, or Slack send whatever that feature needs to its provider.

---

## How it works: the goal-execution pipeline

The pipeline lives mostly in `src/agentic/` and is driven by `GoalRunner` in `src/agentic/loop.py`, which is assembled by `src/system/main.py` with helpers from `src/system/runtime.py` (config, memory, sandbox, budget governor, web researcher, approval gate).

**1. Intake and mode selection.** Your goal arrives from a surface — WebUI chat, WhatsApp, Slack, or the command line — and Aidon picks a mode. **Plan mode** is the default. **Ask mode** runs a guided interview: `InterviewRunner` (`src/agentic/interview.py`) asks questions in chat, fills in placeholders, and produces a `Spec` (`src/agentic/spec.py`) that is verified before planning begins. You can also attach a **spec sheet** — a Markdown requirements document — which is parsed and loaded in place of the interview, or run straight through in **Execute mode** when the goal is already unambiguous.

**2. Recall.** Before planning, Aidon looks up what it already knows. `Memory` (`src/memory/memory.py`) does hybrid retrieval over past episodes and knowledge — conversation history, episodic points promoted to long-term memory, a knowledge base, an entity graph, and prior experience — using dense embeddings (EmbeddingGemma 2) plus keyword/sparse vectors, ranked by the store adapters in `src/memory/stores.py`. The planner queries memory with several query variants so a single phrasing does not hide a relevant past run, and it appends failure lessons from earlier attempts.

**3. Research.** If the goal needs facts from outside, `Researcher` (`src/agentic/research.py`) does real retrieval: web search (Tavily or SearXNG) and YouTube, with an allowlist, grants, a cache, and optional parallel research agents. A deeper researcher can be constructed for long research tasks (`make_deep_researcher` in `runtime.py`). The rule Aidon holds itself to: a fact counts only if a source excerpt actually contains it — not because the model asserted it. Research can also trigger a **replan** (`PlanningMixin._research_and_replan`) when what it finds changes the shape of the work.

**4. Planning as a DAG.** `PlanningMixin._plan` turns the goal, spec, research context, memory, and trusted skills into a plan: steps with deliverables and acceptance criteria. Plans are represented as **DAGs** (`src/agentic/dag.py`) rather than loose lists, so Aidon knows what depends on what and what "done" means per step. The DAG can be validated (`validate`, `validate_strict`), walked in topological order, and converted to plan steps. Saved workflows can be pulled from experience and **adapted to the new goal** rather than replayed blindly (`adapt_dag`, `dag_from_experience`, and the word-mapping/templating helpers in `src/agentic/adapt.py`), and several DAGs can be composed or combined with a join step. Compact routing, ranking, intent routing, and workflow-selection decisions are delegated to a small decision model (Clef 9B) through the `clef_*` modules.

**5. Sandbox execution and verification.** Execution happens inside a `Sandbox` (`src/capabilities/sandbox.py`) — a Modal Sandbox, Docker, a local isolated subprocess (Bubblewrap), or a VM over SSH — with a workdir, timeout, and memory/process/file/CPU limits. `DAGExecutor` (`src/agentic/dag_executor.py`) runs nodes with checkpoints so a crash can resume mid-run, and can run independent nodes in parallel. `ToolRegistry` (`src/capabilities/tools.py`) is the set of tools the loop executes directly, with adopted plugin tools added on top. Every step's output is then **verified by code**, not by the model: `verify_plan` and `check_criterion` (`src/agentic/verify.py`) read deliverables out of the workdir, extract text from PDFs, Office documents, and binaries, and evaluate criteria including budget/currency totals and requested-item checks. An optional **model second opinion** can be layered on top, and it is off by default. Only failed steps are repaired, at most 3 attempts.

**6. Approval — you.** Before any live action, `ApprovalGate` (`src/interface/approval.py`) raises a single decision card and waits. It **fails closed on timeout**: no answer means no live action. You can also approve or reject by replying `approve` or `reject` in WhatsApp or Slack. Pre-approval gates cover related decisions such as adopting a new plugin.

**7. Live execution.** After approval, Aidon executes only what you approved, verifies the results again, and rolls back on failure. Run control (`src/interface/run_control.py`), the trace, and the delivery/report modules track progress, and the final results are delivered back to the surface you started from.

**8. Learn.** The run is persisted: the DAG goes into the DAG library (`DagStore` in `src/agentic/dag_store.py`, which also backs the WebUI DAG editor), new tools and skills are adopted into the library with a lifecycle state, and conversation/episodic knowledge is written to memory. A file-based **governor** (`src/agentic/governor.py`) caps model calls, tokens, and learns per conversation and fails closed. An idle **learn cycle** (`src/agentic/learn_cycle.py`) consolidates the skill library over time.

---

## Installation and setup

### Prerequisites

- **Python 3.12+** on Ubuntu 22.04 (or a compatible Linux host).
- **A model endpoint and API key** for the main agentic model. Aidon is configured for Muse Spark Open via the Baseten API, but the client is generic: `HttpModelClient` speaks an OpenAI-style endpoint, `NativeModelClient` speaks Ollama's native chat API, and `MetaModelAPIClient` speaks Meta's Model API. Any of them can