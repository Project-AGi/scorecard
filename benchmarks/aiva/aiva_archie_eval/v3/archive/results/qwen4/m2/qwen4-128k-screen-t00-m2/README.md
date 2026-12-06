# 🤖 Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an experimental, self-hosted AI agent that takes a goal in plain language and carries it through to a verified result. You tell it what you want — "plan a dinner for two", "make a chart of these numbers", "edit this video" — and Aidon works out the workflow itself: it asks what it needs to know, researches, builds a plan, runs the work in a sandbox, checks the output with code, asks you before anything goes live, and remembers the workflow so the next similar goal is cheaper and faster.

It exists because most people who want to use AI for complex tasks don't know how to write effective prompts or how to guide a model through the necessary steps. Aidon moves that work from the human to the agent: you express the goal, the agent plans, builds the capabilities it needs, and validates its own work — while keeping a human in the loop for every consequential decision.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still under active development; not all planned agentic capabilities are implemented yet.

---

## How it works

A run moves through a fixed pipeline. Each stage is a real module in `src/`, and the whole thing is driven by `GoalRunner` in `src/agentic/loop.py`.

1. **Mode selection.** Plan mode is the default. Ask mode runs a guided interview that turns your chat answers into a verified spec. You can also attach a spec sheet, which supplies the requirements directly, or run straight through in Execute mode.
2. **Intake and interview.** `InterviewRunner` (`src/agentic/interview.py`) conducts the conversation in chat rather than in forms, prefills what it already knows, and saves a `Spec` (`src/agentic/spec.py`). The spec is verified before planning; `parse_spec_sheet` reads an attached Markdown spec sheet into the same model.
3. **Research and recall.** `Researcher` (`src/agentic/research.py`) fetches sources and produces a `ResearchReport` of `Source`-backed facts — a fact is only accepted if a source excerpt actually contains it. In parallel, `Memory` (`src/memory/memory.py`) does hybrid recall over past episodes and knowledge, so prior context can shape the plan.
4. **Planning.** `PlanningMixin` (`src/agentic/planning.py`) builds a plan of steps, deliverables, and acceptance criteria — represented as a directed acyclic graph (`DAG` / `DAGNode` in `src/agentic/dag.py`), not a loose list, so the agent knows what depends on what and what "done" means for each step. It can research and replan (`_research_and_replan`), and it consults failure lessons from memory.
5. **Sandbox execution.** Steps run in an isolated workdir through `Sandbox` (`src/capabilities/sandbox.py`), on one of several backends: Modal Sandbox, Docker, subprocess, or a VM over SSH. `DAGExecutor` (`src/agentic/dag_executor.py`) walks the graph in topological order, supports parallel workers, and writes crash-resume checkpoints so a run can be resumed.
6. **Verification and repair.** `verify_plan` (`src/agentic/verify.py`) checks deliverables by code — reading files, extracting text from PDFs and office documents, checking budget and content criteria — rather than trusting the model's word. Only failed steps are repaired, at most 3 attempts. An optional model second opinion exists but is off by default.
7. **Human approval.** Before any live action, `ApprovalGate` (`src/interface/approval.py`) presents a single decision card and returns a `Decision`. The gate fails closed on timeout: no approval, no live action.
8. **Live execution.** Only what you approved is executed live, then verified again, with rollback on failure.
9. **Learning.** The DAG and any new skills are persisted (`DagStore`, `src/agentic/dag_store.py`), so the next similar goal can recall and adapt the workflow instead of re-planning it (`adapt_experience` in `src/agentic/adapt.py`, `adapt_dag` in `dag.py`). The run is then finalized with a delivery summary and report.

Underneath the loop, a `Governor` (`src/agentic/governor.py`) enforces file-based caps on calls, tokens, and learns per conversation, and fails closed.

---

## Installation and setup

**What you need**

- Python 3.12+ (the project targets Ubuntu 22.04).
- Your own model endpoint and API key. Aidon has no central Aidon-hosted service — you run the app and WebUI on your own computer or server, and keys stay in your local Aidon configuration, outside this repository.
- Optional, depending on what you use: Docker, Modal (remote sandbox and inference), a local Ollama for the front-end chat model, Tavily or SearXNG for web search, and credentials for integrations such as Gmail, Slack, or the YouTube Data API.

**Commands**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and from `.env` in the Aidon home (`Config.load` / `Config.ensure_home` in `src/system/config.py`). The memory backend is chosen automatically — an existing or configured Qdrant store is preserved, otherwise SQLite+FAISS is preferred, falling back to Qdrant and then plain SQLite; set `AIDON_MEMORY_BACKEND` to force one.

The repository also ships a `docker/` directory (Dockerfile, build ignore rules, and an opt-in desktop demo launcher) and a single `compose.yaml` with standard, development, desktop, and clean-home profiles.

---

## Usage

You can talk to Aidon in four ways, all reaching the same goal loop:

- **WebUI** — `./launch.sh`, then open `http://127.0.0.1:8765/`.
- **Command line** — `./launch.sh --cli` for conversational chat, or `./launch.sh goal "..."` / `python -m src.system.main goal "..."` for a single goal.
- **WhatsApp or Slack** — the same conversation, including approvals: reply `approve` or `reject`.
- **Voice** — with voice on, speech-to-text runs through Muse Voice Transcribe, and Fish Audio provides text-to-speech output.

After you give a goal, Aidon picks a mode (or follows the mode you chose), interviews you if details are missing, researches and recalls, builds a DAG plan, executes it in the sandbox, verifies the deliverables by code, and then stops at an approval card before anything live. Once you approve, it executes, verifies, and rolls back if something fails. The finished workflow and any new skills are saved for reuse.

---

## Key features

- **Natural language and interview as input.** Goals are expressed in plain language; the agent interviews you to fill in gaps, so no programming or AI experience is required. An attached spec sheet can supply requirements instead.
- **DAG workflow planning.** Plans are graphs of steps with dependencies, deliverables, and acceptance criteria, with validation, topological ordering, and crash-resume checkpoints.
- **Workflow recall and adaptation.** Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.
- **Tool, skill, and plugin creation.** Aidon can draft a tool plugin — a directory with a manifest and module files — test it in the sandbox, scan it for unsafe patterns, and adopt it only on human approval. Adopted tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Human-in-the-loop approval.** Every consequential action passes through a decision card that fails closed on timeout, with verification and rollback on failure.
- **Sandboxed execution with code verification.** Multiple isolation backends, resource limits, verification by reading actual deliverables, and repair of only the failed steps (at most 3 attempts).
- **Sourced research.** Web search and YouTube research produce facts tied to source excerpts, with an allowlist, grants, and caching; a deep-research path is available.
- **Memory and knowledge.** SQLite + FAISS or Qdrant stores, EmbeddingGemma 2 embeddings, hybrid dense/sparse retrieval, episodic-to-long-term promotion, retention and pruning, an entity graph, a knowledge base, and redaction.
- **Budgets and governance.** Per-conversation caps on calls, tokens, and learns, enforced file-based and failing closed.
- **Interfaces and automation.** WebUI, messaging, a v1 API, MCP, triggers, a scheduler, and run control.
- **Capability modules.** Search, voice, image generation, charts, documents and office output, GitHub, email, Unity, Playwright MCP, SAM segmentation, and video processing; plus one-way social publishing to Threads and Instagram and YouTube search, metadata, and transcripts.

---

## Where things live

Code is grouped under `src/`, not flat:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — memory stores, embeddings, records, entity graph, KB, experience, redaction
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts

The model layer is one interface with several implementations (`HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, and a `FakeClient` for tests), so the agentic model, the local chat model, and the decision model can be swapped by configuration.

---

## Further reading

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon

Aidon is experimental software built in a 10-day hackathon. Read the security notes before pointing it at anything you care about.