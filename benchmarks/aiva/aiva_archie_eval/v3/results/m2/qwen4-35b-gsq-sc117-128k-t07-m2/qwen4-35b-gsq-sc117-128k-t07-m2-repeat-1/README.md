# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an experimental agent you talk to in plain language. You give it one goal — "plan a dinner for two", "build me a chart of these numbers" — and Aidon works out the steps itself, runs them in a sandbox, checks its own work with code, asks you before anything goes live, and remembers the workflow so a similar goal next time costs less.

It exists because most people who want AI to do complex things for them don't know how to write the prompts or sequence the steps. Aidon tries to remove that burden: you state the outcome you want, and the agent plans, builds the capabilities it needs, and validates what it produced.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still under active development — not every planned capability is implemented yet.

---

## How It Works

A run moves through a fixed pipeline. Each stage below is a real part of the codebase.

### 1. Starting a run

You hand Aidon a goal through one of its surfaces: the WebUI, WhatsApp, Slack, or the command line. `src/system/main.py` is the entry point, and `src/system/runtime.py` builds the pieces a run needs — the model client, the memory store, the sandbox, the governor, the approval gate, and the researcher.

### 2. Choosing a mode

Aidon picks a mode for the goal. **Plan mode** is the default. **Ask mode** runs a guided interview that turns your chat answers into a verified spec before any planning happens. You can also attach a spec sheet to supply the requirements directly, or run straight through in **Execute mode**.

### 3. Interview to a verified spec (Ask mode)

`InterviewRunner` (`src/agentic/interview.py`) asks questions in ordinary chat rather than in forms, and can prefill from a previous goal. The answers are assembled into a `Spec` (`src/agentic/spec.py`), which is verified before it is used, saved, and rendered as a Markdown spec sheet. An attached spec sheet can be parsed and loaded instead of interviewing you.

### 4. Research and recall

Before planning, Aidon gathers context from two directions:

- **Research** — `Researcher` (`src/agentic/research.py`) fetches pages and returns a `ResearchReport` made of `Source` objects. Facts are only accepted when a source excerpt actually contains them, rather than being asserted by the model. Web search and YouTube are the research channels.
- **Recall** — `Memory` (`src/memory/memory.py`) does hybrid retrieval over past episodes and stored knowledge, mixing dense vectors with keyword/sparse matching. Embeddings come from Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch. Points live in SQLite (optionally with FAISS CPU indexes) or in Qdrant; the backend is chosen automatically, preferring an existing or configured Qdrant store, then SQLite+FAISS, then Qdrant, then plain SQLite. `AIDON_MEMORY_BACKEND` forces a specific backend.

### 5. Planning as a DAG

`PlanningMixin` (`src/agentic/planning.py`) builds a plan from the goal, the spec, the research context, recalled experience, and trusted skills. The plan is not a loose list of steps: it is a **directed acyclic graph** (`src/agentic/dag.py`) whose nodes carry dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. The DAG can be validated, topologically ordered, converted to plan steps, composed or combined from several DAGs, and adapted from a saved workflow for a new goal (`adapt.py`, `dag_from_experience`). Research can also trigger a replan.

### 6. Sandbox execution

Work runs somewhere isolated before it touches anything real. `Sandbox` (`src/capabilities/sandbox.py`) runs a command in an isolated workdir with resource limits, and can run on Modal Sandbox, Docker, a local subprocess, or a VM over SSH. `ToolRegistry` (`src/capabilities/tools.py`) holds the tools the loop executes directly; plugin tools are dispatched through `PluginRegistry.call`.

### 7. Verification by code

`verify_plan` (`src/agentic/verify.py`) checks the result against the plan's criteria using code, not opinion: it resolves deliverables in the workdir, reads them, extracts text from PDF, office, and binary files, and evaluates criteria such as budget/currency totals, requested shopping items, and exact requested content. An optional model second opinion exists but is off by default.

### 8. Repair of failed steps

If verification fails, only the failed steps are repaired — never the whole plan — and repair is capped at a small number of attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`). `DAGExecutor` (`src/agentic/dag_executor.py`) checkpoints node results so a run can resume after a crash instead of starting over.

### 9. Human approval

`ApprovalGate` (`src/interface/approval.py`) presents one decision card before any consequential live action. It **fails closed on timeout**: no answer means no action. You can also approve or reject by replying `approve` or `reject` on WhatsApp or Slack.

### 10. Live execution

Only the approved actions run. The result is verified again, and on failure the run rolls back.

### 11. Learning

After a successful run, Aidon persists what it did. The DAG is saved to a file-based library (`dag_store.py`) and can be recalled and adapted to similar goals; new tools and skills are added to the skill library; failure lessons are recorded. The next similar goal reuses and adapts instead of re-planning, which saves tokens and model calls. An idle `learn_cycle` can consolidate and retire entries in the skill library between runs.

### Guardrails that run throughout

A file-based `Governor` (`src/agentic/governor.py`) caps model calls, tokens, and learns per conversation and fails closed when a cap is hit. Budgets, a trace of the run, and security gates and probes sit alongside the pipeline.

---

## Installation and Setup

Aidon targets Python 3.12+ on Ubuntu 22.04, with NVIDIA acceleration supported. Docker is supported, and Modal is used for the remote sandbox and for serving the decision-model inference endpoint. There is **no central Aidon-hosted service** — you run the app and WebUI on your own computer or server, and keys stay in your local Aidon configuration outside this repository.

```sh
# 1. Set up the project and create the Aidon home
./setup.sh

# 2. Fill in your own endpoint, key, and model name
#    in $AIDON_HOME/.env

# 3. Start the WebUI (http://127.0.0.1:8765/)
./launch.sh

# ...or start a conversational command-line chat
./launch.sh --cli

# ...or run a single goal directly
./launch.sh goal "Plan a dinner for two"
```

You can also bypass the launcher and run the entry point directly:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

Configuration is loaded from the environment and from `.env` in the Aidon home (`src/system/config.py`). Optional integrations — Tavily or SearXNG for web search, the YouTube Data API, Gmail API, Slack API, Playwright MCP, Fish Audio for speech output — each need their own local configuration or credentials when you use them.

---

## Usage

Give Aidon a goal in plain language. The ways to talk to it are:

- **WebUI** — `./launch.sh` serves it at `http://127.0.0.1:8765/`.
- **Command line** — `./launch.sh --cli` for a conversational chat, or `./launch.sh goal "..."` / `python -m src.system.main goal "..."` for a single goal.
- **WhatsApp or Slack** — the same conversation works there, and approvals can be answered by replying `approve` or `reject`.

What happens after you send a goal: Aidon selects a mode (Plan by default, Ask for an interview, Execute to run straight through), gathers research and recalled context, builds a DAG plan with deliverables and acceptance criteria, executes it in the sandbox, verifies the output by code, repairs only failed steps up to the attempt cap, and then shows you a single approval card before anything live happens. If you approve, the approved actions run and are verified, with rollback on failure. The finished DAG and any new skills are stored for reuse.

You can also attach a spec sheet to supply requirements up front, and the project exposes a v1 API and MCP surfaces, plus triggers and a scheduler for running work without a live conversation.

---

## Key Features

- **Natural language and interview as input.** You describe the goal in ordinary language; in Ask mode Aidon interviews you to fill in missing details and produces a verified spec before planning. No programming or AI experience is required.
- **Plans as DAGs.** Work is represented as a graph of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means.
- **Workflow reuse and adaptation.** Eligible successful workflows are saved and can be recalled and adapted to similar goals instead of being replayed blindly, reducing repeated planning work.
- **Self-built tools and skills.** Aidon can draft a tool plugin — a directory with a manifest and module files — test it in the sandbox, scan it for unsafe patterns, and adopt it only on human approval. Once adopted, its tools are usable immediately in the current run and in every later goal. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Human in the loop.** Every consequential action passes through human review before it goes live, with verification and rollback on failure. The approval card fails closed on timeout.
- **Sandbox-first execution.** Work runs in Modal Sandbox, Docker, a local subprocess, or over SSH to a VM you operate, with resource limits and an isolation check.
- **Verification by code.** Deliverables are checked against criteria by reading and parsing the actual files, not by trusting the model. An optional model second opinion is available and off by default.
- **Bounded repair.** Only failed steps are repaired, with a hard cap on attempts.
- **Memory.** Hybrid dense-plus-sparse retrieval over episodes and knowledge, stored in SQLite with optional FAISS or in Qdrant, with embeddings from EmbeddingGemma 2, redaction, retention, and an entity graph.
- **Voice and image capabilities.** Speech-to-text via Muse Voice Transcribe lets you speak instead of type; Fish Audio provides text-to-speech; Muse Image 1.0 generates and edits images as a tool, with generation approval-gated and credit-aware; SAM handles segmentation for video editing.
- **Budgets and governance.** File-based caps on calls, tokens, and learns, failing closed, plus run budgets and a trace.

---

## Project Layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/memory/` — SQLite+FAISS and Qdrant stores, embeddings, records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — the goal loop, DAG, adaptation, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing (Threads, Instagram) plus YouTube search, metadata, and transcripts
- `docker/` and `compose.yaml` — Dockerfile, build ignore rules, an opt-in desktop demo launcher, and Compose profiles for standard, development, desktop, and clean-home setups

---

## Models and Services

- **Main agentic model:** Muse Spark Open, via the Baseten API — goal understanding, interviewing, plan and DAG construction, recall and adaptation, repair, and verification.
- **Front-end chat:** Llama 3.2 served through local Ollama, handling lightweight conversational turns so the more expensive agentic calls stay focused. The model choice is configurable.
- **Decision model:** Clef 9B, serving compact routing and ranking decisions such as intent routing and workflow selection; the model ID is configurable and Modal serves the inference endpoint.
- **Speech-to-text:** Muse Voice Transcribe. **Text-to-speech:** Fish Audio.
- **Images:** Muse Image 1.0, used as a tool when a workflow requires one. **Segmentation:** SAM, via the Meta Model API Responses API.
- **Embeddings:** Google EmbeddingGemma 2, loaded locally.
- **Hosting and execution:** Modal for the remote sandbox and Clef inference; Bubblewrap and Docker for local execution; SSH for a VM you already operate.

---

## Further Reading

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, the v1 API, and MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon