# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is a single-agent system you talk to in plain language. You give it one goal — "plan a dinner for two", "research these three vendors and write up a comparison" — and it works out the steps itself, runs them in a sandbox, checks its own work with code, asks you to approve anything that goes live, and remembers what it did so the next similar goal is cheaper and faster.

It exists because most people who want AI to do complex things don't know how to write the prompts or sequence the steps. Aidon moves that work from the human to the agent: you state the outcome, the agent plans, builds whatever tools it needs, and validates the result before handing it back. Autonomy is deliberately capped — nothing unproven goes live, and every consequential action passes a human approval gate.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still experimental. Not every planned agentic capability is implemented yet.

---

## How it works: the goal-execution pipeline

A run is driven by `GoalRunner` in `src/agentic/loop.py`, started from the command line (`src/system/main.py`) or from the WebUI/messaging surfaces. Before a run starts, helpers in `src/system/runtime.py` build the configuration (`src/system/config.py`), the model client (`src/system/model_client.py`), the memory store, the governor, the sandbox, and the approval gate.

**1. Mode selection.** Plan mode is the default. Ask mode runs a guided interview (`src/agentic/interview.py`) that turns your chat answers into a verified specification (`src/agentic/spec.py`), which can be saved as a Markdown spec sheet. An attached spec sheet can supply the requirements directly, and Execute mode runs straight through without planning ceremony.

**2. Research and recall.** The agent gathers real sources rather than relying on model assertions. `src/agentic/research.py` fetches pages behind an allowlist with caching, and produces a `ResearchReport` of facts tied to source excerpts — a fact is kept only if a source excerpt actually contains it. Web search (Tavily or SearXNG) and YouTube search/transcripts feed this stage. In parallel, memory recall (`src/memory/memory.py`) does hybrid retrieval over past episodes and stored knowledge, so prior runs and prior conversations can inform the plan.

**3. Planning.** `src/agentic/planning.py` builds a plan from the goal, the spec, the research context, recalled experience, and failure lessons. The plan is not a loose list of steps: it is a directed acyclic graph (`src/agentic/dag.py`) whose nodes carry dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. The DAG can be validated, topologically ordered, converted to plan steps, composed with other DAGs, or adapted from a saved workflow.

**4. Sandbox execution and verification.** Steps run in an isolated workdir through `src/capabilities/sandbox.py`, which supports Modal Sandbox, Docker, Bubblewrap, plain subprocess, or a VM over SSH, with timeouts and resource limits. The loop only executes tools registered in `src/capabilities/tools.py` (`ToolRegistry`) plus adopted plugin tools. `src/agentic/dag_executor.py` runs the graph with crash-resume checkpoints and optional parallel workers. Results are then verified by code (`src/agentic/verify.py`): deliverables are read back, criteria are checked, and budget or item-count criteria are computed from the actual files. An optional model second opinion exists but is off by default.

**5. Repair.** Only failed steps are repaired, not the whole plan, and attempts are capped (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS` in `src/agentic/run_types.py`). Failure lessons are recorded so the same mistake is less likely to repeat.

**6. Human approval.** Before anything goes live, `src/interface/approval.py` presents one decision card (`ApprovalGate.ask`) and waits. The gate fails closed on timeout — no approval means no live action. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.

**7. Live execution.** Only the approved actions run, in the live path (`src/capabilities/execution.py`), with verification afterwards and rollback on failure. File versions are tracked so changes can be undone.

**8. Learning.** On completion, the run is finalized (`src/agentic/run_finalization.py`): the DAG is saved to the DAG library (`src/agentic/dag_store.py`), new skills are recorded, and experience is written to memory. On the next similar goal, a saved workflow can be recalled and adapted (`src/agentic/adapt.py`, `DAG.adapt_dag`) instead of re-planned from scratch, saving tokens and model calls. An idle self-improvement cycle (`src/agentic/learn_cycle.py`) can consolidate the skill library between runs.

Throughout a run, a governor (`src/agentic/governor.py`) enforces file-based caps on model calls, tokens, and learnings, and fails closed when a cap is reached. Budgets, traces, and run control (`src/agentic/budgets.py`, `src/agentic/trace.py`, `src/interface/run_control.py`) track what happened and allow a run to be inspected or resumed.

---

## Installation and setup

**Prerequisites**

- Python 3.12+ (Ubuntu 22.04 is the reference environment; NVIDIA acceleration is supported)
- A model endpoint and API key for the agentic model — Muse Spark Open via the Baseten API
- Local Ollama serving Llama 3.2 for the front-end chat turns
- A sandbox backend: Modal, Docker, Bubblewrap, or an SSH target VM
- Optional: Qdrant, Fish Audio (TTS), Tavily or SearXNG (web search), YouTube Data API, Gmail API, Slack API, Playwright MCP

**Setup**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and from `$AIDON_HOME/.env` by `src/system/config.py`. Keys stay in your local Aidon configuration, outside the repository. There is no central Aidon-hosted service: you run the app and the WebUI on your own computer or server. If you choose Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to their providers.

A `Dockerfile` lives in `docker/`, and `compose.yaml` is the single Docker Compose file, with standard, development, desktop, and clean-home profiles.

More detail is in the repository guides: `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/SECURITY.md`, and `docs/ARCHITECTURE.md`.

---

## Usage

**Ways to give Aidon a goal**

- **WebUI** — run `./launch.sh` and open `http://127.0.0.1:8765/`
- **Command-line chat** — `./launch.sh --cli`
- **One-shot goal** — `./launch.sh goal "Plan a dinner for two"`, or directly:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

- **Messaging** — the same conversation works on WhatsApp or Slack, including approvals by replying `approve` or `reject`
- **API and MCP** — a v1 API (`src/interface/v1.py`) and an MCP server/client (`src/interface/mcp_server.py`, `mcp_client.py`) are provided for programmatic use

You can also attach a spec sheet to supply requirements up front, or speak to the agent: speech-to-text is handled by Muse Voice Transcribe, and speech output by Fish Audio.

**What happens after you submit a goal**

Aidon picks a mode (Plan by default, Ask for a guided interview, or Execute to run straight through), researches and recalls relevant past work, builds a DAG plan with deliverables and acceptance criteria, executes it in the sandbox, verifies the results by code, repairs only the failed steps (at most 3 attempts), and then shows you a single approval card. Approve it and only the approved actions run live, with verification and rollback on failure. The finished DAG and any new skills are stored, so a similar goal later reuses and adapts them.

---

## Key features

- **Natural language and interview as input.** Goals are expressed in plain language; Ask mode interviews you to fill in missing details and produces a verified spec before planning. No programming or AI experience is required.
- **Self-built tools and skills.** Aidon can draft a tool, test it in the sandbox, scan it for unsafe patterns, and adopt it after human approval. A plugin is a directory with a manifest and module files; once adopted, its tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Human in the loop.** Every consequential action passes human review before it goes live, with verification and rollback on failure. The approval card fails closed on timeout.
- **DAG workflows.** Plans are graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.
- **Sandboxed execution with multiple backends.** Modal Sandbox, Docker, Bubblewrap, subprocess, or an SSH VM, with resource limits and an explicit isolation requirement.
- **Code-based verification.** Deliverables are read back and criteria are checked programmatically; an optional model verifier can be enabled but is off by default.
- **Memory and retrieval.** Google EmbeddingGemma 2 embeddings via Sentence Transformers and PyTorch, with SQLite + FAISS, plain SQLite, or Qdrant backends (automatic selection, or forced with `AIDON_MEMORY_BACKEND`). Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is not enabled.
- **Budgets and governance.** File-based caps on model calls, tokens, and learnings, enforced fail-closed.
- **Capability areas.** The `src/capabilities/` group covers sandbox and execution, tools and plugins, search, voice, GitHub, email, image generation (Muse Image 1.0), charts, Unity, Playwright MCP browser automation, SAM segmentation, and video processing. `src/social/` handles one-way publishing to Threads and Instagram plus YouTube search, metadata, and transcripts. Each integration needs its own credentials or local configuration when used.

---

## Project layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — configuration, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant stores, embeddings, records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — goal loop, DAG, adaptation, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing and YouTube tooling

---

## Status

Aidon is experimental and under active development; components are still being tested as features are added. `docs/ROADMAP.md` describes what is built, what is not built yet, and what is post-hackathon. Post-hackathon ideas include procedural 3D game-asset generation, a dedicated live toolset, a stronger sandbox backend, deterministic plan validation, and a biological simulation layer.