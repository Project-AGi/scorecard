# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an experimental, self-hosted AI agent that takes a goal in plain language and carries it through to a finished, checked result. You tell it what you want — "Plan a dinner for two", "Build me a chart of these numbers" — and Aidon works out the steps itself, runs them in a sandbox, proves the work with code, and asks you for permission before anything goes live.

It exists because most people who want AI to do complex things for them don't know how to write the prompts or sequence the steps. Aidon moves that work onto the agent: you describe the outcome, the agent plans, builds the capabilities it needs, and validates what it produced. A human stays in the loop for the decisions that matter.

Aidon was built from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still under active development. There is no Aidon-hosted service: you run the app and its WebUI on your own computer or server.

---

## How it works

The whole flow lives in the goal loop (`src/agentic/loop.py`, `GoalRunner`), which is assembled by the entry point and driven step by step.

**1. Start-up.** `src/system/main.py` parses the command line, loads `Config` from the environment and from `$AIDON_HOME/.env`, and builds the runtime pieces through helpers in `src/system/runtime.py`: the model client, the memory store, the sandbox, the governor, the approval gate, and the web researcher. Memory is created lazily so a run that never needs it does not pay for it.

**2. Choose a mode.** Plan mode is the default. Ask mode runs a guided interview that turns your chat answers into a verified spec. You can also attach a spec sheet to supply the requirements directly, or run straight through in Execute mode.

**3. Interview and spec (Ask mode).** `InterviewRunner` asks questions in ordinary chat, records each exchange, and fills in a `Spec` object. The spec is verified (`Spec.verify()`), rendered as a Markdown spec sheet, and saved. An attached sheet is parsed with `parse_spec_sheet` and loaded through `load_attached_spec`.

**4. Research and recall.** Before planning, Aidon can gather real material: web search and YouTube via the `Researcher`, which fetches pages (with an allowlist, grants, and a cache) and returns a `ResearchReport` of `Source`s. Facts are only accepted when a source excerpt actually contains them — not because the model asserted them. In parallel, `Memory.recall_both` does hybrid retrieval over past episodes and stored knowledge, and the planning step adds relevant memory context and failure lessons.

**5. Plan as a DAG.** `PlanningMixin._plan` produces a plan of steps. Plans are represented as directed acyclic graphs (`src/agentic/dag.py`): each node carries its dependencies, its deliverable, and its acceptance criteria, so Aidon knows what depends on what and what "done" means for each step. The graph is validated (`validate`, `validate_strict`), ordered topologically, and converted into plan steps. If a similar saved workflow exists, it is recalled and adapted to the new goal (`dag_from_experience`, `adapt_dag`, `adapt_experience`) instead of planning from scratch; saved graphs can also be composed and combined.

**6. Execute in a sandbox.** Work runs away from your machine first. The `Sandbox` runs a command in an isolated workdir with resource limits (timeout, memory, processes, file size, CPU seconds) and can use bubblewrap, Docker, a plain subprocess, a Modal remote sandbox, or a VM you reach over SSH. The loop only executes tools directly through `ToolRegistry`, which confines every call to the run's workdir. `DAGExecutor` walks the graph, checkpointing each node so a run can resume after a crash, and can run independent nodes in parallel.

**7. Verify by code.** `verify_plan` checks the deliverables against the acceptance criteria by reading the actual files — extracting text from PDFs, office documents, and binaries, checking ledger totals and currency amounts — rather than trusting a model's claim. An optional model second opinion exists but is off by default. Only failed steps are repaired, and repair is capped at 3 attempts.

**8. Approve (you).** Before any consequential or live action, `ApprovalGate.ask` presents a single decision card and waits for a `Decision`. The gate fails closed on timeout: no answer means no action. On WhatsApp or Slack you can approve or reject by replying with the word.

**9. Go live.** Only what you approved is executed. The result is verified again, and if it fails, the run rolls back.

**10. Learn.** Successful runs are persisted. `DagStore` saves the workflow graph so a similar future goal can recall and adapt it, and new tools and skills are added to the library. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills are offered to plan prompts. A `Governor` keeps file-based caps on calls, tokens, and learns per conversation and fails closed when a cap is hit.

---

## Installation and setup

Aidon targets Python 3.12+ on Ubuntu 22.04. Docker is used for the Docker execution backend, and Modal is used for the remote sandbox and for the decision-model inference endpoint in the deployed setup. You will need your own model endpoint, API key, and model name.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is read from the environment and from `$AIDON_HOME/.env` by `src/system/config.py`. Keys stay in your local Aidon configuration, outside the repository. The repo also ships a `Dockerfile` under `docker/` and a single `compose.yaml` with standard, development, desktop, and clean-home profiles.

---

## Usage

You give Aidon a goal in plain language. There are four ways to talk to it:

- **WebUI** — `./launch.sh` serves the interface at `http://127.0.0.1:8765/`.
- **Command line** — `./launch.sh --cli` for a conversational chat, or `./launch.sh goal "..."` / `python -m src.system.main goal "..."` for a single goal.
- **WhatsApp or Slack** — the same conversation, including approvals by replying `approve` or `reject`.
- **Voice** — with voice on, speech is transcribed with Muse Voice Transcribe so you can speak instead of type; Fish Audio provides spoken output.

After you send a goal, Aidon picks a mode, researches and recalls what it needs, builds a DAG plan, runs it in the sandbox, verifies the deliverables by code, and then shows you one approval card before anything live happens. You get a run report at the end, and the workflow is saved for reuse.

---

## Key features

- **Natural language and interview as input.** Goals are expressed in plain language; Ask mode interviews you to fill in missing details and produces a verified spec before planning, so no programming or AI experience is required.
- **DAG planning.** Plans are graphs of steps with dependencies, deliverables, and acceptance criteria — not loose lists — with validation, topological ordering, and parallel execution.
- **Sandboxed execution.** Runs execute in Modal, Docker, a local subprocess, bubblewrap, or over SSH to your own VM, with resource limits and workdir confinement.
- **Code-based verification.** Deliverables are checked against criteria by reading the files, with an optional model second opinion that is off by default.
- **Bounded repair.** Only failed steps are retried, at most 3 attempts.
- **Human approval, fail-closed.** One decision card before any live action; a timeout means no action; approvals also work over WhatsApp and Slack.
- **Rollback on failure.** Live execution is limited to approved actions and is rolled back if it fails.
- **Tool and skill creation.** Aidon can draft a tool plugin — a directory with a manifest and module files — test it in the sandbox, scan it for unsafe patterns, and adopt it only after human approval. Adopted tools are usable immediately in the current run and in every later goal.
- **Skill lifecycle.** Skills progress from candidate to validated to trusted; only trusted skills enter plan prompts.
- **Workflow recall and adaptation.** Eligible successful workflows are saved and can be recalled and adapted to similar goals, saving planning work, tokens, and calls.
- **Memory and knowledge.** SQLite with optional FAISS indexes, or Qdrant, with EmbeddingGemma 2 embeddings, hybrid dense/sparse retrieval, retention pruning, and promotion of episodes into long-term knowledge.
- **Research with sources.** Web search and YouTube research produce facts tied to source excerpts, with an allowlist and caching.
- **Budgets and governance.** File-based caps on model calls, tokens, and learns, failing closed.
- **Interfaces beyond chat.** A v1 API, MCP server and client, triggers, and a scheduler are part of the interface layer.

---

## Models and supporting services

Meta models power the agentic core: **Muse Spark Open** (via the Baseten API) for reasoning, planning, adaptation, repair, and verification; **Muse Image 1.0** for optional image and diagram work, approval-gated and credit-aware; **Muse Voice Transcribe** for speech-to-text; and **SAM** for segmentation in video editing.

Non-Meta components handle the rest: local **Ollama serving Llama 3.2** for lightweight conversational turns; **Clef 9B** (served on Modal) for compact routing and ranking decisions; **EmbeddingGemma 2** loaded locally through Sentence Transformers and PyTorch for embeddings; **Fish Audio** for text-to-speech; and optional integrations such as Tavily or SearXNG for web search, the YouTube Data, Gmail, and Slack APIs, Playwright MCP for browser automation, and FFmpeg and Pillow for media processing. Each optional integration needs its own local configuration or credentials.

---

## Project layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — configuration, model client, and `main.py`, the entry point
- `src/agentic/` — goal loop, DAG, adaptation, interview, verification, budgets, trace, research
- `src/memory/` — memory stores, embeddings, knowledge base, experience, redaction
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, image, video, and more
- `src/social/` — one-way social publishing plus YouTube search, metadata, and transcripts

---

## Further reading

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheets, tools and plugins, triggers, budgets, trace, v1 API, and MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon

Aidon is experimental. It was built during a 10-day hackathon, and not all planned agentic capabilities are implemented yet.