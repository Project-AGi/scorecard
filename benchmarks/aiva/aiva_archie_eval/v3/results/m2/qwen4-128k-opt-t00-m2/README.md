# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is a self-hosted agent you talk to in plain language. You tell it one goal — "plan a dinner for two", "build me a chart of these numbers" — and it works out the steps itself, runs them in a sandbox, checks its own work with code, and asks you before anything goes live. It exists because most people who want AI to do complex tasks don't know how to write the prompts or sequence the steps; Aidon tries to do that planning work for you, while spending as little time and tokens as it can.

Aidon was built from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still experimental: components are being tested as features are added. There is no Aidon-hosted service — you run the app and its WebUI on your own computer or server, and your keys stay in your local configuration.

---

## How it works

A goal moves through a single pipeline, from the moment you type it to the moment Aidon reports back.

**1. You give it a goal.** The goal arrives through one of the surfaces in `src/interface/`: the WebUI, WhatsApp, Slack, or the command line. `src/system/main.py` parses the command line, builds the runtime (memory, sandbox, governor, approval gate, researcher), and hands the goal to `GoalRunner` in `src/agentic/loop.py`.

**2. It chooses a mode.** Plan mode is the default. Ask mode runs a guided interview that turns your chat answers into a verified spec before any planning happens. You can also attach a spec sheet, which supplies the requirements directly, or run straight through in Execute mode.

**3. It interviews you (Ask mode).** `InterviewRunner` (`src/agentic/interview.py`) asks questions in ordinary chat rather than in forms, prefills what it can from earlier exchanges, and fills in a `Spec` (`src/agentic/spec.py`). The spec is verified by code (`Spec.verify()`) and can be rendered as a Markdown spec sheet you can read, edit, and re-attach.

**4. It researches and recalls.** Before planning, Aidon gathers context two ways. It does real research — web search (Tavily or SearXNG) and YouTube — through `Researcher` (`src/agentic/research.py`), which fetches sources under an allowlist and records them as `Source` objects in a `ResearchReport`; facts are only accepted when a source excerpt actually contains them. In parallel it does hybrid recall over past episodes and knowledge in memory, so a similar goal you have run before can inform this one.

**5. It plans as a DAG.** `PlanningMixin` (`src/agentic/planning.py`) builds a plan of steps, each with a deliverable and acceptance criteria, structured as a directed acyclic graph (`src/agentic/dag.py`) rather than a loose list, so Aidon knows what depends on what and what "done" means for each step. The DAG is validated and topologically ordered before execution. If a recalled workflow is close enough, it is adapted to the new goal (`adapt.py`, `DAG.adapt_dag`) instead of being replayed blindly or planned from scratch.

**6. It executes in a sandbox.** Steps run in an isolated workdir through `Sandbox` (`src/capabilities/sandbox.py`), using Modal Sandbox, Docker, a local subprocess, or a VM you reach over SSH. The sandbox applies resource limits (memory, processes, file size, CPU seconds, timeout) and can be told to require isolation. Tools are dispatched through `ToolRegistry` (`src/capabilities/tools.py`), which confines file access to the run's workdir. `DAGExecutor` (`src/agentic/dag_executor.py`) runs nodes in dependency order, optionally in parallel, and writes checkpoints so a run can resume after a crash.

**7. It verifies by code.** `verify_plan` (`src/agentic/verify.py`) checks the deliverables and criteria against what is actually on disk — reading files, extracting text from PDFs, office documents, and binaries, checking ledger totals and currency amounts — rather than trusting the model's say-so. An optional model second opinion exists but is off by default.

**8. It repairs only what failed.** Failed steps are repaired, not the whole plan, and only up to a bounded number of attempts (`MAX_ATTEMPTS`, with a separate cap on plan repairs). Failure lessons are noted so the same mistake is less likely next time.

**9. You approve.** Before any live action, `ApprovalGate` (`src/interface/approval.py`) presents a single decision card. The gate fails closed on timeout: no approval, no live action. On WhatsApp or Slack you can approve or reject by replying.

**10. It goes live — only what you approved.** Approved actions execute, are verified again, and are rolled back on failure where the plan is reversible.

**11. It learns.** The successful DAG is saved to the DAG library (`DagStore`), and any new tools or skills are persisted with their lifecycle state. The next similar goal recalls and adapts that workflow instead of re-planning, which saves tokens and model calls. An idle learn cycle (`learn_cycle.py`) can consolidate the skill library between runs.

**12. It reports.** Run finalization and delivery summary produce the result and run statistics, and a trace records what happened along the way.

Throughout the run, a `Governor` (`src/agentic/governor.py`) enforces file-based caps on model calls, tokens, and learns per conversation, and fails closed when a cap is reached.

---

## Installation and setup

Aidon targets Python 3.12+ on Ubuntu 22.04. Docker is supported for local execution, and Modal can host the remote sandbox and the decision-model endpoint; neither is required to run the app locally.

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

You can also bypass the launcher and call the entry point yourself:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

Configuration is loaded from the environment and from `.env` in the Aidon home (`src/system/config.py`). `Config.load(home)` reads it, `ensure_home()` creates the directories it needs, and `AIDON_MEMORY_BACKEND` lets you force a memory backend (`sqlite-faiss`, `sqlite`, or `qdrant`) instead of letting Aidon pick one. Optional integrations — web search, YouTube, Gmail, Slack, Fish Audio, Playwright MCP — need their own credentials or local setup when you use them.

---

## Usage

**WebUI.** `./launch.sh` serves the interface at `http://127.0.0.1:8765/`. This is the main way to talk to Aidon, watch runs, and manage settings, workflows, and DAGs.

**Command line.** `./launch.sh --cli` gives you a conversational chat in the terminal. `./launch.sh goal "..."` (or `python -m src.system.main goal "..."`) runs one goal and exits.

**WhatsApp and Slack.** The same conversation works over either channel, including approvals: reply `approve` or `reject` to a decision card.

**Spec sheets.** Instead of answering interview questions, you can attach a spec sheet that already contains the requirements; Aidon parses it and uses it as the verified spec.

**What happens next.** After you submit a goal, Aidon picks a mode, researches and recalls, builds a DAG plan, runs it in the sandbox, verifies the deliverables by code, repairs any failed steps within the attempt limit, and then stops at an approval card if the plan calls for a live action. Once you approve, it executes the approved actions, verifies them, and reports back with the results and run statistics.

---

## Key features

- **Natural language and interview as input.** You describe a goal in plain language; in Ask mode Aidon interviews you to fill in the gaps and produces a verified spec, so no programming or prompt-engineering experience is needed.
- **Plans as DAGs.** Work is represented as a graph of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means.
- **Workflow reuse and adaptation.** Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.
- **Sandbox-first execution.** Everything runs isolated first — Modal Sandbox, Docker, subprocess, or an SSH-reachable VM — with resource limits and confined tool access.
- **Verification by code, not assertion.** Deliverables and criteria are checked against real files and real source excerpts; an optional model verifier is off by default.
- **Human approval, fail-closed.** One decision card before any live action, with verification and rollback on failure. A timeout means no approval.
- **Self-built tools and skills.** Aidon can draft a tool plugin (a directory with a manifest and module files), test it in the sandbox, scan it for unsafe patterns, and adopt it only on human approval — after which its tools work in the current run and every later goal. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Memory and recall.** SQLite with optional FAISS indexes, or Qdrant, with EmbeddingGemma 2 embeddings loaded locally; hybrid dense/sparse retrieval over episodes, knowledge, and conversation history, with retention and pruning.
- **Budgets and governance.** Per-conversation caps on model calls, tokens, and learns, enforced file-based and fail-closed.
- **Voice and images.** Speech-to-text via Muse Voice Transcribe so you can speak instead of type, text-to-speech via Fish Audio, and optional image generation and editing via Muse Image 1.0 as an approval-gated, credit-aware tool.
- **More capabilities.** Search, GitHub, email, charts, documents, video (with SAM segmentation), Unity, Playwright MCP browser automation, webcam/computer use, an optional 3D avatar viewer, and one-way social publishing to Threads and Instagram plus YouTube search, metadata, and transcripts.

---

## Where the code lives

Code is grouped under `src/`, not flat:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/agentic/` — the goal loop, DAG, adaptation, interview, validation, budgets, trace, research
- `src/memory/` — memory stores, embeddings, knowledge base, experience, redaction
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, and the rest
- `src/social/` — one-way social publishing and YouTube
- `docker/` and `compose.yaml` — container build and Compose profiles

Model access goes through `src/system/model_client.py`, which exposes one interface (`chat`, `chat_stream`, `chat_response`) over several backends: an HTTP client, a native Ollama chat client, a Meta Model API client, and a fake client for testing.

---

## Models and services

- **Muse Spark Open** (Baseten API) — the main agentic model: goal understanding, interviewing, plan and DAG construction, recall and adaptation, repair, and verification.
- **Llama 3.2** via local Ollama — lightweight front-end conversational turns.
- **Clef 9B** — compact routing and ranking decisions such as intent routing and workflow selection; the model ID is configurable.
- **Muse Image 1.0** — optional image and diagram generation, used as a tool.
- **Muse Voice Transcribe** — speech-to-text. **Fish Audio** — text-to-speech. **SAM** — segmentation for video editing.
- **EmbeddingGemma 2** — local embeddings for memory retrieval.

---

## Further reading

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md`, `docs/CONFIGURATION.md` — prerequisites, setup, models, and the Aidon home
- `docs/USAGE.md` — WebUI, messaging, the core loop, spec sheets, tools and plugins, triggers, budgets, trace, v1 API, and MCP
- `docs/ARCHITECTURE.md`, `docs/SECURITY.md` — run order, components, storage, and trust boundaries
- `docs/ROADMAP.md` — what is built, what is not built yet

Aidon is released under the Apache-2.0 license and is marked experimental.