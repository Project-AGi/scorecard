# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an experimental agent that takes a single goal written in plain language and carries it through to completion: it researches, plans, executes in a sandbox, verifies its own work with code, asks a human to approve anything consequential, and then remembers what it did so the next similar goal is cheaper.

It exists to close a simple gap. Many people want to use AI to accomplish complex tasks, but don't know how to write effective prompts or how to guide an AI through the necessary steps. Aidon's answer is to let the AI work out the workflow itself, while using as little time and tokens as possible: the user states a goal, and the agent plans, builds the capabilities it needs, and validates its work.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still under active development — not all planned agentic capabilities are implemented yet. There is no central Aidon-hosted service: you run the app and its WebUI on your own computer or server.

---

## How it works: from goal to completion

A goal moves through a fixed pipeline. Each stage below is a real stage of the run.

### 1. Choose a mode

Aidon accepts a goal in natural language and picks a mode for handling it. **Plan mode is the default.** **Ask mode** runs a guided interview in the conversation, turning your chat answers into a verified specification instead of guessing at missing details. An attached spec sheet can also supply the requirements directly, and **Execute mode** runs straight through without an interview.

The interview is conducted in chat, not in forms: it asks for what is missing, records the exchange, and produces a `Spec` that is verified before planning begins. A previously used spec can be prefilled, and related goals are recognised so you are not asked the same questions again.

### 2. Research and recall

Before planning, Aidon gathers real material rather than relying on model assertions. It can search the web and YouTube, and it performs hybrid recall over past episodes and stored knowledge. Facts are only accepted when a source excerpt actually contains them; retrieved material is kept as sources with a research report attached to the run.

### 3. Plan

The agent builds a plan as a **directed acyclic graph (DAG)**, not a loose list. Each node carries its arguments, its deliverable, what it depends on, and the acceptance criteria that define "done" for that step. The DAG can be validated, topologically ordered, reordered, modified, composed from several DAGs, or converted into plan steps for execution. Research can trigger a replan, and past failure lessons are folded into the plan.

### 4. Sandbox execution and verification

The plan runs in an isolated environment: a **Modal Sandbox, Docker, a local subprocess, or a VM over SSH**. The sandbox applies resource limits (memory, processes, file size, CPU seconds) and can be configured to require isolation and to allow or deny network access. Only the sandbox tools are executed directly by the loop.

Results are then verified **by code, not by assertion**: deliverables are read back from the workdir, criteria are checked individually, and specialised checks exist for things like budget totals and requested items. An optional model second opinion is available but is off by default. Only failed steps are repaired, and repair is capped at a small number of attempts.

### 5. Human approval

Before anything goes live, you get **one decision card**. The approval gate presents the kind, title, and body of the action and waits for your decision. It **fails closed on timeout** — no answer means no live action. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.

### 6. Live execution

Only the approved actions are executed. The run verifies the outcome and **rolls back on failure**, so the agent's autonomy never outruns its owner's consent.

### 7. Learn

Finally, the run persists what it learned: the DAG and any new skills. Eligible successful workflows are saved to a file-based DAG library and can be recalled and adapted to similar goals — the saved workflow is generalised and re-instantiated for the new goal rather than replayed blindly. This is what saves tokens and model calls on the next run. An idle learn cycle can also consolidate and retire entries in the skill library.

Throughout the run, a **governor** enforces file-based caps on model calls, tokens, and learns, and fails closed when a cap is reached.

---

## Installation and setup

**Prerequisites:** Python 3.12+ on Ubuntu 22.04 (NVIDIA acceleration is supported). Docker is supported, and a single `compose.yaml` provides standard, development, desktop, and clean-home profiles. See `docs/INSTALLATION.md` for the full prerequisite list.

Setup is three steps: run the setup script, fill in your own model endpoint, key, and model name in the `.env` file under your Aidon home, then launch.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and from `.env` in the Aidon home directory (`Config.load`, `default_home`, `load_dotenv`). Keys stay in your local Aidon configuration, outside this repository. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to their providers.

---

## Usage

Give Aidon a goal in plain language. The same conversation works from several surfaces:

- **WebUI** — start it with `./launch.sh` and open `http://127.0.0.1:8765/`.
- **Command line** — `./launch.sh --cli` for conversational chat, or pass a goal directly:

```sh
./launch.sh goal "Plan a dinner for two"
# equivalent:
python -m src.system.main goal "Plan a dinner for two"
```

- **WhatsApp and Slack** — the same conversation, including approvals by replying `approve` or `reject`.

After you submit a goal, Aidon chooses a mode (Plan by default, Ask for a guided interview, or Execute to run straight through), researches and recalls, builds a DAG plan, executes it in the sandbox, verifies the results by code, and then presents a single approval card before any live action. Once you approve, it executes only what you approved, verifies, and rolls back on failure. The interface layer also exposes a v1 API, MCP server and client, triggers, and a scheduler.

---

## Key features

- **Natural language and interview as input.** State a goal in plain language; in Ask mode the agent interviews you to fill in missing details and produces a verified spec before planning. No programming or AI experience is required.
- **Self-built tools and skills.** Aidon can draft a tool, test it in the sandbox, scan it for unsafe patterns, and adopt it only on human approval. A tool plugin is a directory with a manifest and module files; once adopted, its tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Human in the loop.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. The approval card fails closed on timeout.
- **DAG workflows.** Plans are DAGs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means. Successful workflows are saved and can be recalled and adapted to similar goals.
- **Verification by code.** Deliverables are read back and checked against criteria; an optional model verifier can be enabled as a second opinion but is off by default.
- **Isolated execution.** Modal Sandbox, Docker, Bubblewrap, subprocess, or a VM over SSH, with resource limits and an explicit isolation requirement.
- **Memory.** SQLite + FAISS is preferred, with Qdrant and plain SQLite as fallbacks; embeddings come from Google EmbeddingGemma 2 loaded locally. Hybrid dense and sparse retrieval is supported, with retention, pruning, and promotion of episodic memory to long-term memory.
- **Budgets and governance.** File-based caps on calls, tokens, and learns, enforced fail-closed.
- **Optional integrations.** Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API for their respective features; Playwright MCP for browser automation; Fish Audio for speech output; Muse Voice Transcribe for speech-to-text; SAM for segmentation in video editing; FFmpeg and Pillow for media processing. Each requires its own local configuration or credentials when used.

---

## Models and services

- **Agentic reasoning:** Muse Spark Open via the Baseten API — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier.
- **Front-end chat:** Llama 3.2 served locally through Ollama, handling lightweight conversational turns so the more expensive agentic calls stay focused on planning and tool work. The model choice is configurable.
- **Decision routing:** Clef 9B, served by Modal, handles compact routing and ranking decisions such as intent routing and workflow selection. The model ID is configurable.
- **Images (optional):** Muse Image 1.0, used as a tool only when a workflow requires an image, with generation approval-gated and credit-aware.
- **Speech:** Muse Voice Transcribe for speech-to-text; Fish Audio for text-to-speech.
- **Embeddings:** EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch.

---

## Project layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — configuration, model client, and `main.py`, the entry point
- `src/memory/` — memory stores, embeddings, records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — goal loop, DAG, adaptation, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing to Threads and Instagram, plus YouTube search, metadata, and transcripts

---

## Status and further reading

Aidon is experimental. It was built during a ten-day hackathon, and components continue to be tested as features are added. The roadmap documents what is built, what is not built yet, and what is post-hackathon.

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — what is built, what is not, and what is planned