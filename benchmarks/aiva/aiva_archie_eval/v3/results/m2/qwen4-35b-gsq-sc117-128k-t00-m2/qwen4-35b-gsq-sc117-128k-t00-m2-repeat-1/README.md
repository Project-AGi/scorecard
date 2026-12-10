# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is a single agent you talk to in plain language. You give it one goal — "plan a dinner for two", "build me a chart of these numbers" — and it works out the steps itself, runs them in a sandbox, checks its own work with code, asks you to approve anything that goes live, and remembers the workflow so the next similar goal is cheaper and faster.

It exists because most people who want AI to do complex things for them don't know how to write effective prompts or how to guide a model through the necessary steps. Aidon's answer is to let the agent figure out the workflow for its user's goal, while spending as little time and as few tokens as it can. The user supplies intent; Aidon supplies planning, tool-building, execution, and verification.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still experimental: components are being tested as features are added, and not every planned agentic capability is implemented yet.

---

## How it works: the goal-execution pipeline

A run is a single pipeline. When you hand Aidon a goal, the following steps happen in order.

**1. Mode selection.** Aidon picks how to treat your input. **Plan mode** is the default: the goal goes straight into planning. **Ask mode** runs a guided interview in the conversation — Aidon asks questions in chat, fills in the missing details, and turns your answers into a *verified spec* before any planning happens. You can also attach a spec sheet to supply the requirements directly, or run straight through in **Execute mode**. The interview and the spec are the same conversation whether you are in the WebUI, on WhatsApp, on Slack, or on the command line.

**2. Research and recall.** Before planning, Aidon gathers context. It can do real research — web search and YouTube — and it does hybrid recall over past episodes and stored knowledge. The rule it follows is that facts count only if a source excerpt actually contains them, so research output is evidence with sources rather than model assertion.

**3. Planning as a DAG.** The plan is not a loose list of steps. It is a directed acyclic graph: each step carries its dependencies, its deliverable, and its acceptance criteria, so Aidon knows what depends on what and what "done" means for each step. The graph can be validated, topologically ordered, reordered, modified, composed, and converted into plan steps.

**4. Sandbox execution and verification.** Steps execute in an isolated sandbox — a Modal Sandbox, Docker, a local subprocess, or a VM over SSH — with resource limits applied. Results are verified by code, not by opinion: deliverables are read back and checked against the acceptance criteria (including checks that read PDF, office, and binary text, and criteria derived from budgets, requested items, or exact requested content). An optional model second opinion exists but is off by default. If a step fails, only the failed step is repaired, and repairs are capped at a small number of attempts (at most 3).

**5. Your approval.** Before anything consequential goes live, Aidon presents one decision card and waits for you. The gate fails closed on timeout — no answer means no live action. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.

**6. Live execution.** Only the approved actions run. Aidon executes them, verifies the outcome, and rolls back on failure.

**7. Learning.** After a successful run, the DAG and any new skills are persisted. The next similar goal can recall and adapt that workflow instead of re-planning from scratch, which saves tokens and model calls. Adaptation is not blind replay: saved workflows are generalized and re-instantiated for the new goal, and tools and skills are re-checked for it.

### Where this lives in the code

The pipeline is spread across grouped packages under `src/`:

- `src/system/` — configuration (`config.py`), the model client (`model_client.py`), runtime construction helpers (`runtime.py`), and `main.py`, the entry point.
- `src/agentic/` — the goal loop (`loop.py`, `GoalRunner`), planning (`planning.py`, `plan_execution.py`, `plan_run.py`), the DAG and its executor (`dag.py`, `dag_executor.py`, `dag_store.py`), adaptation (`adapt.py`), the interview and spec (`interview.py`, `spec.py`), research (`research.py`, `deep_research.py`), verification (`verify.py`, `verifier_model.py`), repair, budgets and the governor (`governor.py`), trace, and metrics.
- `src/memory/` — the memory and knowledge framework: SQLite + FAISS and Qdrant stores, EmbeddingGemma embeddings, entity graph, knowledge base, experience records, redaction, and retention.
- `src/interface/` — the WebUI, messaging (WhatsApp and Slack), the v1 API, MCP, triggers, scheduler, the approval gate, and run control.
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video.
- `src/social/` — one-way social publishing (Threads and Instagram) plus YouTube search, metadata, and transcripts.

`src/` has no top-level modules; only `__init__.py` and the groups above.

---

## Installation and setup

**What you need**

- Python 3.12+ (the project is developed against Ubuntu 22.04; NVIDIA acceleration is supported).
- Your own model endpoint, API key, and model name. Aidon talks to several models and services, and you configure them yourself.
- Optionally Docker, or Modal, depending on which sandbox backend you want to use.

**Setup**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
```

Configuration is loaded from the environment and from a `.env` file inside your Aidon home directory (`$AIDON_HOME`). The `Config` object reads that home, exposes the workdir and library directory, and creates the home if it is missing. Keys stay in your local Aidon configuration, outside this repository.

**Launch**

```sh
./launch.sh                              # WebUI at http://127.0.0.1:8765/
./launch.sh --cli                        # conversational command-line chat
./launch.sh goal "Plan a dinner for two" # one-shot goal from the shell
```

The same entry point can be run directly:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

There is also a `docker/` directory with a Dockerfile and an opt-in desktop demo launcher, and a single `compose.yaml` with standard, development, desktop, and clean-home profiles.

**Hosting and data.** Aidon has no central Aidon-hosted service: you run the app and the WebUI on your own computer or server, and the local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to their providers.

---

## Usage

**Ways to talk to Aidon**

- **WebUI** — start it with `./launch.sh` and open `http://127.0.0.1:8765/`.
- **Command line** — `./launch.sh --cli` for a conversational chat, or `./launch.sh goal "..."` / `python -m src.system.main goal "..."` for a single goal.
- **WhatsApp and Slack** — the same conversation runs over messaging, and you can approve or reject by replying `approve` or `reject`.

**What happens after you send a goal**

Aidon selects a mode (Plan by default, Ask for a guided interview, Execute to run straight through), gathers research and recalled context, builds a DAG plan with deliverables and acceptance criteria, executes it in the sandbox, verifies the results by code, repairs only failed steps within the attempt cap, and then shows you a single approval card before any live action. Once you approve, it executes only what you approved, verifies, and rolls back on failure. Finally it persists the DAG and any new skills for reuse.

Along the way you can watch the run through the trace and run-control surfaces, and the run is bounded by budgets and by a governor that caps calls, tokens, and learns per conversation and fails closed.

---

## Key features

**Natural language and interview as input.** Aidon understands goals in plain natural language and can interview you to fill in missing details, so people without programming or AI experience can drive an autonomous agent by talking to it. Ask mode produces a verified spec before planning; an attached spec sheet can supply the requirements instead.

**Self-built tools and skills.** Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows, including niche ones tailored to your own task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval — after which its tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

**Human in the loop for decisions.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts). The approval card fails closed on timeout.

**DAG workflows, saved and reused.** Plans are DAGs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time. The DAG executor also keeps crash-resume checkpoints, so a run can be resumed rather than restarted.

**Memory and retrieval.** A memory framework records conversation, episodic, and knowledge points, embeds them with EmbeddingGemma 2 (loaded locally through Sentence Transformers and PyTorch), and searches them with hybrid dense/sparse ranking. Backends are SQLite + FAISS or Qdrant, with automatic selection that preserves an existing or configured Qdrant store, otherwise prefers SQLite + FAISS and falls back to Qdrant, then plain SQLite. Set `AIDON_MEMORY_BACKEND` to force a backend. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is not enabled. Memory also supports forgetting, pruning, retention decay, promotion of episodic points into long-term memory, and conversation summaries.

**Sandboxed execution with multiple backends.** Commands run in an isolated workdir on Modal, Docker, a local subprocess, or a VM over SSH, with memory, process, file-size, and CPU limits applied, and network availability controlled.

**Verification by code.** Deliverables are read back and checked against criteria, with text extraction for PDF, office, and binary formats, plus criteria derived from budgets, requested items, and exact requested content. An optional model verifier can be enabled as a second opinion; it is off by default.

**Models.** Muse Spark Open (via the Baseten API) is the main agentic model: goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results; lightweight phases can use a fast model tier to keep costs down. Muse Image 1.0 generates and edits images and diagrams for workflows that need them, through the same API key and endpoint as the chat model, with generation approval-gated and credit-aware. Muse Voice Transcribe provides speech-to-text so you can speak to the agent instead of typing. Llama 3.2, served through local Ollama, handles the front-end chat experience. SAM provides segmentation for video editing.

**Supporting stack.** Clef 9B handles compact routing and ranking decisions such as intent routing and workflow selection, served by Modal. Fish Audio provides text-to-speech. Optional integrations include Tavily or SearXNG for web search, the YouTube Data API, Gmail API, and Slack API, Playwright MCP for browser automation, and Three.js with three-vrm for an optional 3D avatar viewer. FFmpeg and Pillow support video and image processing. These integrations need their own local configuration or credentials when used.

---

## Project status

Aidon was built in ten days and is under active development. The repository's roadmap lists post-hackathon direction that is **not** built yet, including procedural 3D game-asset generation beyond cube, sphere, and cylinder primitives, a dedicated live toolset as a subsystem, a stronger sandbox backend spike, deterministic plan validation with a canonical plan format and cross-file validator, and a biological simulation layer exploring bio-inspired neural circuits.

---

## Further reading

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams.
- `docs/INSTALLATION.md` — prerequisites, setup, and launch.
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home.
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
- `docs/SECURITY.md` — trust boundaries and safe operation.
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries.
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon.

A standalone intro deck is available at `demo/assets/index.html`.