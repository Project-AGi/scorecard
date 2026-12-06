# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is a self-hosted agent you drive with plain language. You tell it one goal — "Plan a dinner for two", "Build me a chart of these numbers", "Edit this video" — and Aidon works out the workflow itself: it asks what it needs to know, researches, builds a plan as a dependency graph, runs that plan in a sandbox, checks the results with code, asks you to approve the consequential parts, runs them for real, and remembers the workflow so the next similar goal is cheaper and faster.

It exists because most people who want AI to do complex things don't want to write effective prompts or hand-hold an agent through every step. Aidon takes the goal as the input and does the prompting, planning, tool-building, and validating on your behalf — while keeping a human in the loop for the decisions that matter.

Aidon was built from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still under active development. There is no Aidon-hosted service: you run the app and its WebUI on your own computer or server, and your keys stay in your local Aidon configuration.

---

## How it works: the goal-execution pipeline

The whole system is one loop, implemented by `GoalRunner` in `src/agentic/loop.py`, with the entry point in `src/system/main.py`. Here is the flow from your goal to completion.

### 1. Intake and mode selection

Your goal arrives from a surface — the WebUI, the command line, WhatsApp, or Slack — and Aidon picks a mode. **Plan mode** is the default: the agent goes straight to planning. **Ask mode** runs a guided interview first. You can also attach a spec sheet, which supplies the requirements directly, or use **Execute mode** to run straight through.

### 2. Interview and verified spec (Ask mode)

In Ask mode, `InterviewRunner` (`src/agentic/interview.py`) conducts the interview in ordinary chat rather than in forms. It fills in missing details, prefills from a previous goal when the new goal is related, and records the exchanges. When it is done it produces a `Spec` (`src/agentic/spec.py`) — the structured statement of the goal, its requirements, and its budget — and **verifies** it, so the plan is built from a checked specification instead of a vague sentence. An attached spec sheet is parsed into the same structure.

### 3. Research and recall

Before planning, Aidon gathers context two ways. It does real research — web search and YouTube — through a `Researcher` (`src/agentic/research.py`) that fetches sources and returns a `ResearchReport` of facts **with sources**; a fact only counts if a source excerpt actually contains it, rather than being a model assertion. In parallel it does hybrid recall over memory: past episodes and stored knowledge, retrieved by dense and sparse vectors and merged with reciprocal rank fusion. Planning then uses that research context, and can replan against it.

### 4. Planning as a DAG

`PlanningMixin` (`src/agentic/planning.py`) builds the plan: steps, each with a deliverable and acceptance criteria, plus the dependencies between them. The plan is a **directed acyclic graph** (`src/agentic/dag.py`), not a loose list, so Aidon knows what depends on what and what "done" means for each step. The DAG is validated (`validate`, `validate_strict`), ordered topologically, and converted into plan steps for execution.

### 5. Sandbox execution

Nothing unproven goes live. The plan runs first in a sandbox — a Modal Sandbox, Docker, a local subprocess with Bubblewrap isolation, or a VM over SSH — inside an isolated workdir with resource limits (memory, processes, file size, CPU seconds, network policy). `DAGExecutor` (`src/agentic/dag_executor.py`) walks the graph, can run independent nodes in parallel, and writes checkpoints so a crashed run can resume instead of restarting. Tools are dispatched through the `ToolRegistry` (`src/capabilities/tools.py`), which is the only tool surface the loop executes directly, plus any adopted plugins.

### 6. Verification and repair

Results are checked by code, not by the model's opinion. `verify_plan` (`src/agentic/verify.py`) reads the actual deliverables in the workdir — including text extracted from PDFs, Office files, and binaries — and evaluates each acceptance criterion against them, with special handling for budget/currency criteria and for exact requested content. An optional model verifier can give a second opinion, but it is off by default. Only **failed** steps are repaired, and only up to 3 attempts.

### 7. Human approval

Before anything consequential goes live, you get one decision card. `ApprovalGate` (`src/interface/approval.py`) asks you to approve or reject, with a title and body describing what will happen. The gate **fails closed on timeout**: no answer means no live action. On WhatsApp or Slack you can approve or reject by simply replying `approve` or `reject`.

### 8. Live execution

Only the approved work runs for real. Aidon executes the approved actions, verifies the results again, and rolls back on failure.

### 9. Learning and reuse

Finally the run is learned from. The DAG is saved to the DAG library (`DagStore`), and any new tools or skills produced during the run are committed. The next time a similar goal arrives, Aidon recalls the saved workflow and **adapts** it (`src/agentic/adapt.py`, `adapt_dag`) — generalizing the old nodes and instantiating them for the new goal — instead of planning from scratch. That saves tokens and model calls over time. An idle learn cycle (`src/agentic/learn_cycle.py`) can also consolidate the skill library between runs, subject to a daily cap.

Throughout the run, a `Governor` (`src/agentic/governor.py`) enforces file-based caps on model calls, tokens, and learns per conversation, failing closed, and a trace records what happened.

---

## Installation and setup

### Prerequisites

- **Python 3.12+** (developed and badged for Ubuntu 22.04)
- An API endpoint, key, and model name for the agentic model (Muse Spark Open via the Baseten API in the reference setup)
- Optional, depending on what you want to use:
  - **Docker** and/or **Modal** for sandboxed execution
  - **Ollama** serving Llama 3.2 for the local front-end chat turns
  - **Qdrant** if you want the vector store there instead of SQLite + FAISS
  - **Tavily or SearXNG** for web search, **YouTube Data API**, **Gmail API**, **Slack API**, **Playwright MCP**, **Fish Audio** for speech output, **Muse Voice Transcribe** for speech input, **Muse Image 1.0** for images, **SAM** for segmentation

### Setup

```sh
./setup.sh
# then fill in your own endpoint, key, and model name in $AIDON_HOME/.env
```

`setup.sh` prepares the Aidon home directory. Configuration is loaded from the environment and from `$AIDON_HOME/.env` by `Config` (`src/system/config.py`), which also creates the home, workdir, and library directories if they are missing.

### Launch

```sh
./launch.sh                              # WebUI at http://127.0.0.1:8765/
./launch.sh --cli                        # conversational command-line chat
./launch.sh goal "Plan a dinner for two" # one-shot goal from the shell
```

The same entry point works without the wrapper script:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

There is also a `docker/` directory with a Dockerfile and an opt-in desktop demo launcher, and a single `compose.yaml` with standard, development, desktop, and clean-home profiles.

---

## Usage

### Giving Aidon a goal

You can talk to Aidon four ways:

- **WebUI** — `./launch.sh` and open `http://127.0.0.1:8765/`. This is the main surface, and it also exposes settings, runs, workflows, and the DAG editor.
- **Command line** — `./launch.sh --cli` for a conversational chat, or `./launch.sh goal "..."` / `python -m src.system.main goal "..."` for a single goal.
- **WhatsApp** and **Slack** — the same conversation, including approvals by replying `approve` or `reject`.
- **v1 API and MCP** — `src/interface/` also ships an HTTP v1 API and MCP server/client, so other programs can drive Aidon.

### What happens after you send a goal

Aidon chooses its mode (Plan by default, Ask for an interview, or Execute to run straight through), researches and recalls, builds the DAG, runs it in the sandbox, verifies the deliverables by code, and repairs only the failed steps. When it reaches something consequential, it stops and shows you a decision card. You approve or reject — and if you approve, it runs the approved actions live, verifies again, and rolls back on failure. You then get a run report, and the workflow is saved for reuse.

---

## Key features

- **Natural language and interview as input.** Goals are expressed in plain language; Ask mode interviews you to fill in the gaps and produces a verified spec, so no programming or AI experience is needed. An attached spec sheet can supply requirements instead.
- **DAG-based planning.** Plans are graphs of steps with dependencies, deliverables, and acceptance criteria, validated before execution and executed with parallelism and crash-resume checkpoints.
- **Sandbox-first execution.** Modal Sandbox, Docker, local Bubblewrap/subprocess, or a VM over SSH, with resource limits and an explicit isolation check.
- **Code-based verification.** Deliverables are read and their criteria checked by code; an optional model verifier can add a second opinion (off by default).
- **Targeted repair.** Only failed steps are repaired, at most 3 attempts.
- **Human-in-the-loop approval.** One decision card before any live action, fail-closed on timeout, and approvable by reply on WhatsApp or Slack.
- **Rollback on failure.** Live execution verifies and rolls back if a step fails.
- **Tool and skill creation.** Aidon drafts tools, tests them in the sandbox, scans them for unsafe patterns, and adopts them only on human approval — after which they are usable in the current run and every later goal. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Workflow learning and adaptation.** Successful DAGs are saved to a library and recalled and adapted to similar goals, reducing repeated planning work.
- **Hybrid memory and RAG.** EmbeddingGemma 2 embeddings over SQLite + FAISS (preferred) or Qdrant, with dense and sparse retrieval merged by RRF, episodic-to-long-term promotion, retention and pruning, conversation history, and redaction.
- **Grounded research.** Web search and YouTube research that returns facts with source excerpts, plus a deep-research mode.
- **Budgets and governance.** A file-based governor caps model calls, tokens, and learns per conversation and fails closed.
- **Voice and images.** Muse Voice Transcribe for speech-to-text, Fish Audio for text-to-speech, and Muse Image 1.0 as an approval-gated, credit-aware tool for workflows that need an image.
- **Optional integrations.** GitHub, Gmail, Slack, YouTube search/metadata/transcripts, one-way Threads and Instagram publishing, Playwright MCP browser automation, SAM segmentation and video processing, charts, and an optional Three.js/three-vrm avatar viewer.

---

## Models and supporting services

| Role | Model / service |
| --- | --- |
| Main agentic model | Muse Spark Open (Baseten API) |
| Front-end chat | Llama 3.2 via local Ollama |
| Decision model | Clef 9B (Modal-served) for compact routing and ranking, including intent routing and workflow selection |
| Speech-to-text | Muse Voice Transcribe |
| Text-to-speech | Fish Audio |
| Images (optional) | Muse Image 1.0 |
| Segmentation | SAM, via the Meta Model API Responses API |
| Embeddings | Google EmbeddingGemma 2, loaded locally with Sentence Transformers and PyTorch |
| Vector store | SQLite + FAISS (preferred) or Qdrant; `AIDON_MEMORY_BACKEND` forces a backend |
| Sandbox / inference hosting | Modal, Docker, Bubblewrap, or SSH to your own VM |

`src/system/model_client.py` hides all of this behind one `ModelClient` interface, with HTTP, native-chat (Ollama), and Meta Model API implementations, plus a `FakeClient` stand-in that returns a canned reply.

---

## Repository layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant stores, embeddings, records, entity graph, KB, experience, redaction
- `src/agentic/` — goal loop, DAG, adaptation, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing (Threads, Instagram) plus YouTube search, metadata, and transcripts
- `docker/` and `compose.yaml` — Dockerfile, build rules, desktop demo launcher, and Compose profiles

---

## Guides

- [Features](docs/FEATURES.md) — the four hackathon capabilities and workflow diagrams
- [Installation](docs/INSTALLATION.md) — prerequisites, setup, and launch
- [Configuration](docs/CONFIGURATION.md) — models, `.env`, and the Aidon home
- [Usage](docs/USAGE.md) — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP
- [Security notes](docs/SECURITY.md) — trust boundaries and safe operation
- [Architecture](docs/ARCHITECTURE.md) — run order, components, storage, and security boundaries
- [Roadmap](docs/ROADMAP.md) — what is built, what is not built yet, and what is post-hackathon

---

## Status

Aidon is experimental. It was