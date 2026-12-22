# 🤖 Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is a self-hosted AI agent that takes a single goal described in plain natural language and carries it through to completion — researching, planning, building, testing, and delivering — while keeping a human in the loop for every consequential decision. You talk to it like you would a capable assistant; it figures out the workflow on its own.

It was built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) to solve a practical problem: most people want AI to accomplish complex tasks but don't know how to write effective prompts or orchestrate multi-step workflows. Aidon removes that barrier by letting the agent design, build, and validate its own plan, so a user with no programming or AI background can drive an autonomous system simply by describing what they want.

The project is experimental and under active development.

---

## How It Works

The pipeline below is what happens from the moment a user states a goal until the result is delivered. Every stage is implemented in the codebase and described here in prose.

### 1. Intake and Mode Selection

The user expresses a goal in plain language — "Plan a dinner for two," "Write a blog post about X," or any other request. Aidon accepts this through chat (WebUI), WhatsApp, Slack, or the command line.

Aidon then selects an operating mode:

- **Plan mode** (default) — the agent proceeds directly to researching and building a plan.
- **Ask mode** — a guided interview begins. The agent asks clarifying questions in chat to fill in missing details, and the answers are assembled into a verified specification (`Spec`) before any planning starts. The user can also attach a prepared spec sheet (a Markdown document) that the agent parses into the same `Spec` structure.
- **Execute mode** — a pre-existing plan is run straight through without replanning.

The `Config` object (loaded from `.env` and the environment) determines which models, backends, and budgets are active. The `Config.load` class method reads the Aidon home directory and environment variables to produce the runtime configuration.

### 2. Research and Recall

Before (or during) planning, the agent gathers context:

- **Web research** — the `Researcher` class performs real fetches (with an optional allowlist and redirect blocking), returning a `ResearchReport` of sourced claims. The agent can also use YouTube search, metadata, and transcript tools found in `src/social/`.
- **Memory recall** — the `Memory` class queries past episodes, knowledge, and experience using hybrid search (dense vectors from EmbeddingGemma 2 plus sparse keyword vectors) over SQLite+FAISS or Qdrant stores. Recall is budgeted so the agent doesn't flood the context window.
- **Skill and DAG recall** — past successful workflows stored in the `DagStore` are retrieved by goal similarity. The `adapt` module generalizes a saved DAG's nodes to the new goal rather than replaying it blindly.

Only facts that appear in a source excerpt are treated as verified; the agent does not assert unverified claims as fact.

### 3. Planning (DAG Construction)

The `GoalRunner` (in `src/agentic/loop.py`) calls into the `PlanningMixin` to build a plan. The plan is not a flat list — it is a **directed acyclic graph (DAG)** of steps, where each node (`DAGNode`) has an id, arguments, a deliverable description, and a dependency edge (`depends_on`). The `DAG` class provides `topological_order`, `validate`, `validate_strict`, and `compute_levels` so the agent knows what depends on what and what "done" means for each step.

If the initial plan has gaps (e.g., a step references a tool or resource that doesn't exist), the agent can replan (up to `MAX_REPLANS` times) or invoke `_research_and_replan` to gather more context and revise.

### 4. Sandbox Execution and Verification

The plan is executed in an **isolated sandbox**. The `Sandbox` class (in `src/capabilities/sandbox.py`) runs commands within resource limits (memory, CPU, file size, time) using whichever backend is configured: Modal (remote), Docker, Bubblewrap (local), a plain subprocess, or an SSH target to a VM.

The `ToolRegistry` (in `src/capabilities/tools.py`) holds the tools the agent can call directly during execution. Tools are confined to the sandbox workdir.

After each step (or batch of steps) completes, the `verify_plan` function (in `src/agentic/verify.py`) checks the deliverables against the acceptance criteria defined in the plan. Verification is evidence-based — it reads files, checks currency totals, validates content, and confirms that the deliverable actually exists and meets the stated criteria. An optional model-based second opinion (off by default) can be requested.

If a step fails, the agent attempts repair, but **at most 3 attempts** (`MAX_ATTEMPTS`) per step and a bounded number of plan-wide repairs (`MAX_PLAN_REPAIRS`). Only the failed steps are repaired; passing steps are not re-run.

The `DAGExecutor` (in `src/agentic/dag_executor.py`) handles step-by-step or parallel execution, with **crash-resume checkpoints** so a interrupted run can pick up where it left off.

### 5. Human Approval

Before any action that has real-world side effects (sending an email, publishing content, executing a live command), Aidon presents a single **decision card** to the human. This is handled by the `ApprovalGate` (in `src/interface/approval.py`), which calls back into the user's chosen surface (WebUI, WhatsApp, Slack, or CLI). The gate **fails closed on timeout** — if the user doesn't respond within the configured window, the action is denied by default. The user can also approve or reject by simply replying "approve" or "reject" on WhatsApp or Slack.

The `Governor` (in `src/agentic/governor.py`) enforces file-based caps on model calls, token usage, and self-learning operations per conversation, so the agent's autonomy is bounded even within an approved run.

### 6. Live Execution

Only the actions that passed the approval gate are executed in the live environment. The agent verifies the live result the same way it verified the sandbox result. If something goes wrong in the live step, the agent performs a **rollback** rather than leaving a broken state.

### 7. Learning and Persistence

After a successful run, the agent persists the DAG (via `DagStore.learn`) and any new or updated skills. Skills follow a **candidate → validated → trusted** lifecycle managed by the `LifecycleStore` (in `src/capabilities/skill_lifecycle.py`). Only trusted skills are injected into future plan prompts.

The `Memory` class records the episode (conversation context, deliverables, outcomes) so future goals can recall and adapt. An idle **learn cycle** (`run_learn_cycle`) periodically consolidates the skill library, retiring skills that consistently fail and promoting ones that succeed.

The net effect: the next time a user asks for a similar goal, Aidon recalls the saved DAG, adapts it to the new specifics, and skips the planning work it already did — saving tokens and model calls.

---

## Installation and Setup

Aidon runs on your own machine or server. There is no hosted service; you host the app and WebUI yourself.

### Prerequisites

- **Python 3.12 or later**
- **Ubuntu 22.04** (or a compatible Linux environment)
- **NVIDIA GPU** (optional, for local model acceleration)
- **Docker** (optional, for sandbox isolation and the Docker Compose setup)
- A **Modal** account (optional, for remote sandbox execution and Clef inference hosting)
- A **Baseten** API key for the Muse Spark Open reasoning model (or configure a compatible endpoint)
- Optional: local **Ollama** with Llama 3.2 for the front-end chat, **Qdrant** or SQLite+FAISS for memory, **Fish Audio** key for text-to-speech, and keys for any messaging or integration APIs you want to enable (WhatsApp, Slack, Gmail, etc.)

### Setup

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
```

The `setup.sh` script creates the Aidon home directory, writes a starter `.env`, and installs Python dependencies. After running it, edit the `.env` file under `$AIDON_HOME` to set your model endpoint, API key, and model name.

### Launch

```sh
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also run it directly:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

A Docker Compose file (`compose.yaml`) is included with standard, development, desktop, and clean-home profiles if you prefer containerized setup.

---

## Usage

### Giving Aidon a Goal

You can talk to Aidon in the same way you'd talk to a capable assistant. The supported surfaces are:

- **WebUI** — open `http://127.0.0.1:8765/` in a browser after launching with `./launch.sh`.
- **Command line** — run `./launch.sh --cli` for an interactive chat session, or pass a goal directly: `./launch.sh goal "Write a 500-word product description for a ceramic mug"`.
- **WhatsApp or Slack** — send a message to the configured number or channel. The agent replies in the same thread.
- **Speech** — if the voice feature is enabled, you can speak to the agent. Muse Voice Transcribe converts your speech to text; Fish Audio can return a spoken response.

You don't need to write prompts in a special format. Plain English is the input. If you're in Ask mode, the agent will interview you to clarify details before it starts planning.

### What Happens After You Give a Goal

1. The agent confirms the mode and, if needed, asks clarifying questions.
2. It researches the topic (web, YouTube, its own memory) and recalls any relevant past workflows.
3. It builds a DAG plan with steps, deliverables, and acceptance criteria.
4. It executes the plan inside the sandbox, verifying each step's output by code.
5. It presents the result (and any live-action proposal) to you for approval.
6. Once you approve, it executes the live action, verifies, and rolls back on failure.
7. It saves the successful workflow and any new skills for future reuse.

You can watch progress in the WebUI, check the trace, and review the DAG in the WebUI's DAG editor.

### Attached Spec Sheet

If you prefer to write requirements yourself, prepare a Markdown spec sheet and attach it to your message. The agent parses it with `parse_spec_sheet` into a structured `Spec` (with budget, deliverables, and criteria) and uses it as the verified specification for the run, skipping the interview.

---

## Key Features

**Natural-language goal input with guided interview**
Give a goal in plain language, or choose Ask mode and let the agent interview you in chat to produce a verified spec. The same conversation works across WebUI, WhatsApp, Slack, and CLI.

**Self-growing capabilities (tools, skills, plugins)**
Aidon can draft, sandbox-test, and adopt new tools and skills tailored to a user's task. A tool plugin is a directory with a manifest and module files; it is tested in the sandbox, scanned for unsafe patterns, and adopted only after human approval. Once adopted, its tools are available immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

**Human-in-the-loop approval with fail-closed safety**
Every consequential action passes through a human decision card before it goes live. The approval gate fails closed on timeout. Work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts). Approvals can also be given by replying "approve" or "reject" on WhatsApp or Slack.

**DAG-based workflow planning and recall**
Plans are represented as directed acyclic graphs with explicit dependencies, deliverables, and acceptance criteria. Successful workflows are saved to the DAG store and can be recalled and adapted to similar goals, reducing repeated planning work.

**Evidence-based verification and rollback**
The verifier checks actual file contents, currency totals, and deliverable existence against the plan's criteria. An optional model second opinion is available but off by default. Live actions that fail trigger a rollback rather than leaving a broken state.

**Hybrid memory with vector search**
Memory uses EmbeddingGemma 2 for dense embeddings and keyword-based sparse vectors for hybrid retrieval, stored in SQLite+FAISS or Qdrant. The agent recalls past episodes, knowledge, and experience to inform new plans without flooding the context window.

**Multiple execution backends**
The sandbox supports Modal (remote), Docker, Bubblewrap (local), plain subprocess, and SSH to a VM, so you can match the isolation level and hardware to your task.

**Budget governance**
A file-based governor caps model calls, token usage, and self-learning operations per conversation, keeping costs and autonomy in check.

**Multi-model architecture**
Muse Spark Open (via Baseten) handles the main agentic reasoning. Llama 3.2 (local Ollama) handles lightweight conversational turns. Clef 9B (via Modal) handles compact routing and ranking decisions. Muse Image 1.0 generates images when a workflow requires them. Muse Voice Transcribe handles speech-to-text. EmbeddingGemma 2 produces embeddings locally. This keeps expensive calls focused on planning and tool work.

**Checked execution with crash-resume**
The DAG executor records checkpoints for each completed node, so if a run is interrupted (crash, timeout, manual stop), it can resume from the last checkpoint rather than restarting from scratch.

---

## Project Layout

Code lives in `src/`, organized into five groups:

| Directory | Purpose |
|---|---|
| `src/system/` | Configuration, model client, and `main.py` (entry point) |
| `src/agentic/` | Goal loop, DAG, planning, verification, research, adaptation, interview, budgets, trace |
| `src/capabilities/` | Sandbox, tools, plugins, search, voice, image, video, GitHub, email, SAM, and other execution tools |
| `src/interface/` | WebUI, messaging (WhatsApp/Slack), v1 API, MCP server, triggers, scheduler, approval gate |
| `src/memory/` | Memory stores (SQLite, FAISS, Qdrant), embeddings, entity graph, knowledge base, experience, redaction |
| `src/social/` | One-way social publishing (Threads, Instagram) and YouTube search/transcripts |

There are no top-level modules in `src/` beyond `__init__.py` and the group directories.

---

## Status

Aidon is **experimental**. It was built from scratch during a 10-day hackathon, and not all planned agentic capabilities are implemented yet. The codebase is under active development, with components continuing to be tested as features are added. See the [Roadmap](docs/ROADMAP.md) for what is built, what is not, and what is post-hackathon.