# Aidon

Aidon is an autonomous AI agent for **safe, verifiable goal execution**. You tell it one goal in plain language — in the web chat, on WhatsApp or Slack, or on the command line — and Aidon works out the workflow itself, builds the capabilities it needs, runs that work in a sandbox, proves the results with code, asks you before anything goes live, and remembers the workflow so the next similar goal starts from an adapted plan instead of from zero.

It exists because many people want to use AI for complex tasks but do not know how to write effective prompts or how to guide an AI through the necessary steps. Aidon's answer is to let the agent figure out the workflow, while spending as little time and as few tokens as it can, and to keep the human in charge of the decisions that matter.

Aidon was built from scratch during the **Meta Global AI Developer Hackathon** (26 October – 4 November 2026). It is experimental and still under active development: not every planned agentic capability is implemented yet. It is licensed Apache-2.0.

Aidon has **no central Aidon-hosted service** — you run the app and the WebUI on your own computer or server. Local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to those providers. Your keys stay in your local Aidon configuration, outside the repository.

---

## How it works: the goal-execution pipeline

The core loop lives in `src/agentic/loop.py`. `GoalRunner.run(goal, spec, research_report, live_actions)` takes a goal, an optional verified spec, an optional research report, and the set of live actions, and drives the whole run. The flow, end to end:

1. **Choose a mode.** Plan mode is the default: Aidon plans and executes. **Ask mode** runs a guided interview in chat that turns your answers into a verified spec before any planning happens. You can also attach a spec sheet, which supplies the requirements directly, or run straight through in **Execute mode**. The interview (`src/agentic/interview.py`) produces a `Spec` (`src/agentic/spec.py`) that is verified and can be written out as a Markdown spec sheet; a previously attached spec can be loaded, and fields can be prefilled from an earlier run.

2. **Research and recall.** Aidon gathers real sources — web search and YouTube — before planning. `src/agentic/research.py` fetches pages and returns `Source` and `ResearchReport` objects: facts count only when a source excerpt contains them, rather than being model assertions. At the same time it does hybrid recall over past episodes and knowledge (`src/memory/memory.py`), so prior context can inform the plan.

3. **Plan.** The plan is built as a **directed acyclic graph**, not a loose list: steps with dependencies, deliverables, and acceptance criteria (`src/agentic/dag.py`, `src/agentic/planning.py`). The graph can be validated, topologically ordered, converted to plan steps, edited, reordered, merged, or composed, and it can be adapted from a previously saved workflow instead of being written from scratch.

4. **Sandbox.** The plan executes in an isolated sandbox — Modal Sandbox, Docker, a local subprocess, Bubblewrap, or a VM you reach over SSH (`src/capabilities/sandbox.py`). Only sandbox tools are executed directly (`src/capabilities/tools.py`). Results are verified **by code**, with an optional model second opinion that is off by default (`src/agentic/verify.py`). Only failed steps are repaired, at most 3 attempts. Execution can run sequentially or in parallel, and checkpoints let a run resume after a crash (`src/agentic/dag_executor.py`).

5. **Approve (you).** Before any live action, you get **one decision card** (`src/interface/approval.py`, `ApprovalGate.ask`). It **fails closed on timeout**: if no decision arrives, nothing goes live. You can also approve or reject by replying `approve` or `reject` on WhatsApp or Slack.

6. **Live.** Aidon executes only what you approved, verifies the outcome, and rolls back on failure.

7. **Learn.** The DAG and any new skills are persisted. Eligible successful workflows are saved to a file-based DAG library (`src/agentic/dag_store.py`), so the next similar goal can recall and adapt them — saving tokens and model calls. Skills move through a **candidate → validated → trusted** lifecycle (`src/capabilities/skill_lifecycle.py`), and only trusted skills enter plan prompts. An idle learn cycle can consolidate the skill library under daily caps (`src/agentic/learn_cycle.py`).

Throughout the run, a **governor** enforces file-based caps on model calls, tokens, and learns, and fails closed (`src/agentic/governor.py`). Budgets, traces, and run statistics are recorded so you can see what happened.

---

## Installation and setup

**What you need**

- Linux (Ubuntu 22.04 is the reference environment) with **Python 3.12+**.
- A model endpoint and API key. Aidon talks to models through one client interface (`src/system/model_client.py`) with HTTP, native-chat, and Meta Model API clients, so you point it at your configured endpoint, key, and model name.
- **Docker** and/or **Modal** if you want sandboxed execution there; local Bubblewrap or subprocess execution also works.
- Optional: **Ollama** serving Llama 3.2 for the lightweight conversational front-end; **Qdrant** or FAISS for memory backends; API credentials for integrations such as Tavily/SearXNG, YouTube Data API, Gmail, Slack, Fish Audio, and Playwright MCP.

**Setup**

```sh
./setup.sh
# then fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
```

Configuration is loaded from the environment and a `.env` file by `Config.load(home)` (`src/system/config.py`). The Aidon home directory holds your configuration, workdir, and library directory, and is created on demand (`ensure_home()`). Memory backend selection can be forced with `AIDON_MEMORY_BACKEND`.

There is also a single `compose.yaml` with standard, development, desktop, and clean-home profiles, and a Dockerfile under `docker/` if you prefer to run it in Docker.

---

## Usage

Start the WebUI, the conversational CLI, or give a goal directly:

```sh
./launch.sh                      # WebUI at http://127.0.0.1:8765/
./launch.sh --cli                # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
python -m src.system.main goal "Plan a dinner for two"   # same entry point, run directly
```

The entry point is `src/system/main.py`. It parses command-line arguments, can start the WebUI, and builds the runtime pieces — configuration, memory, sandbox, governor, approval gate, and researcher — through the helpers in `src/system/runtime.py` before handing your goal to `GoalRunner`.

**Ways to talk to Aidon**

- **WebUI** at `http://127.0.0.1:8765/` — chat, run monitoring, settings, and a DAG editor.
- **Command line** — `--cli` for conversational chat, or `goal "..."` for a single goal.
- **WhatsApp and Slack** — the same conversation works there, including approvals by replying `approve` or `reject`.
- **A spec sheet** — attach one to supply requirements directly instead of interviewing.

**What happens after you give a goal:** Aidon resolves the mode, may interview you to produce a verified spec, researches with sources and recalls past episodes and knowledge, builds a DAG plan, executes it in the sandbox, verifies results with code, repairs only failed steps (at most 3 attempts), presents a single approval card before any live action, executes only what you approved with rollback on failure, and then persists the DAG and any new skills. Triggers and a scheduler loop (`src/interface/triggers.py`, `src/interface/scheduler_loop.py`) exist for scheduled runs, which use their own approval path.

---

## Key features

- **Natural language and interview as source input.** Goals are expressed in plain language; Ask mode interviews you until the details are complete and produces a verified spec, so people without programming or AI experience can drive the agent by talking to it.
- **Grows its own capabilities.** Aidon can draft tools and skills, test them in the sandbox, scan them for unsafe patterns, and adopt them only on human approval. A plugin is a directory containing a manifest and module files; once adopted, its tools are usable immediately in the current run and in every later goal.
- **Human in the loop for decisions.** Every consequential action passes through human review before it goes live, with verification and rollback on failure, a fail-closed approval card on timeout, and approval by reply on WhatsApp or Slack.
- **DAG workflow generation and reuse.** Plans are DAGs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means per step. Eligible successful workflows are saved and can be recalled, generalized, and adapted to similar goals.
- **Evidence-based verification.** Deliverables are checked by reading them — including text extracted from PDFs and office documents — plus currency and content criteria derived from the goal (`src/agentic/verify.py`). An optional model verifier can be enabled, off by default.
- **Layered memory.** SQLite plus FAISS is preferred, with Qdrant and plain SQLite as alternatives, using EmbeddingGemma embeddings, hybrid dense/sparse ranking, short-term and episodic recording, promotion to long-term memory, retention pruning, redaction, and an entity graph.
- **Sandboxed execution with resource limits.** Timeouts, memory, process count, file size, and CPU seconds are configured per sandbox, and isolation is requested and reported.
- **Budgets and governance.** File-based caps on calls, tokens, and learns, failing closed, keep a runaway run bounded.
- **Integrations.** Web search (Tavily or SearXNG), YouTube search/metadata/transcripts, Gmail, Slack, Playwright MCP for browser automation, GitHub tools, image generation, charts, Unity, SAM segmentation, video processing, voice input and Fish Audio text-to-speech, and one-way publishing to Threads and Instagram.

---

## Project layout

Code lives under `src/`, grouped rather than flat:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/memory/` — memory stores, embeddings, records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — the goal loop, DAG, adaptation, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing and YouTube features
- `docker/` and `compose.yaml` — container build and profiles

---

## Models and services

- **Main agentic model:** Muse Spark Open, via the Baseten API — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results.
- **Front-end chat:** Llama 3.2 served by local Ollama, for lightweight conversational turns.
- **Decision model:** Clef 9B, served by Modal, for compact routing and ranking decisions such as intent routing and workflow selection.
- **Speech-to-text:** Muse Voice Transcribe, when voice is on.
- **Images, optional:** Muse Image 1.0, used as a tool only when a workflow requires one.
- **Segmentation:** SAM, for video editing.
- **Embeddings:** Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch.
- **Speech output:** Fish Audio. **Sandbox and inference hosting:** Modal; local execution via Bubblewrap or Docker, or SSH to a VM you operate.

Model IDs, endpoints, and the memory backend are configurable.

---

## Guides and status

Documentation lives in `docs/`: `FEATURES.md`, `INSTALLATION.md`, `CONFIGURATION.md`, `USAGE.md`, `SECURITY.md`, `ARCHITECTURE.md`, and `ROADMAP.md`. An intro deck is at `demo/assets/index.html`, and a 3-minute demo video is listed as coming soon.

Aidon is still in development. Items such as procedural 3D game-asset generation, a dedicated live toolset, a stronger sandbox backend, deterministic plan validation, and a biological simulation layer are direction for after the hackathon, not built features today.