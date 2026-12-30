# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

You tell Aidon one goal in plain language — "Plan a dinner for two" — and Aidon works out the workflow itself: it clarifies what you meant, researches, plans the work as a dependency graph, runs it in a sandbox, checks the results with code, and asks you to approve anything that goes live before it happens. It then keeps the workflow so the next similar goal does not have to be planned from scratch.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (26 October – 4 November 2026), is licensed Apache-2.0, and is explicitly **experimental**: components are still being tested as features are added, and not every planned agentic capability is implemented yet.

## Why it exists

Aidon starts from a simple observation: many people want to use AI to accomplish complex tasks, but they do not know how to write effective prompts or how to guide an AI through the necessary steps. Aidon's answer is to let the AI figure out the workflow for completing its user's goal, while using as little time and as few tokens as possible. The user supplies intent; Aidon supplies the method, the checks, and the request for permission.

There is no central, Aidon-hosted service to sign up for. You run the application and its web interface on your own computer or server. Local model, memory, and sandbox options keep their data on that machine; if you choose Modal for remote execution, the configured sandbox work directory is sent to Modal, and integrations such as Fish Audio, Gmail, or Slack send only the data their feature requires, to their providers. Keys stay in your local Aidon configuration, outside this repository.

## How it works: from a goal to completion

A run is a single pipeline. Each stage below is one step of that pipeline, in order.

1. **Mode selection.** Aidon picks how to handle your message. Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified specification. An attached spec sheet can also supply the requirements directly, and Execute mode runs straight through.
2. **Clarify and specify.** On a goal run, conversation context is gathered from memory. When a specification is needed, the interview runs in chat rather than in form cards: it asks a bounded number of questions, can prefill from a previous related goal, and produces a `Spec`. That spec is checked by code (`Spec.verify()` against the spec template's placeholders) before it is used, and is rendered as a Markdown spec sheet that can be edited and attached back to Aidon later. An attached sheet is parsed and validated on load.
3. **Research and recall.** Aidon looks outward and inward before committing to a plan. Outward: web search (Tavily or SearXNG) and YouTube search/transcripts through a researcher that respects an allow list, per-request grants, and a cache, and that can be run in a deeper research mode. Inward: memory recall across stored episodes and stored knowledge. Recall is hybrid — dense vectors plus keyword/sparse retrieval fused with reciprocal rank fusion — over a local store. The important rule is evidence: a fact is carried into planning only when a fetched source excerpt actually contains it, so research results arrive as claims with sources rather than model assertions. Past failure lessons for the goal are attached as a note.
4. **Plan.** The plan is not a loose to-do list. It is a directed acyclic graph: nodes carry arguments, deliverables, dependencies, and acceptance criteria, and the graph can be validated and put into topological order. Trusted skills from the skill library are the material available for plan prompts, so planning draws on capabilities Aidon already knows work. If research changes the picture, the plan is re-planned, with a bound on replanning rounds. Only tools registered with the tool registry are executed directly by the loop.
5. **Sandbox execution.** Steps run in an isolated working directory in the configured execution backend: a Modal sandbox, Docker, local Bubblewrap or a plain subprocess, or a VM you already operate over SSH. The sandbox enforces limits on memory, process count, file size, and CPU seconds, says loudly when isolation is not available, and can be run with network access off. Tool calls are dispatched through the registry, with results returned as tool output. File writes can be versioned so a step can be rolled back later.
6. **Verification by code.** "Done" is decided by code, not by the model's own opinion. Each acceptance criterion is checked against the working directory; deliverables are opened and read (including text extracted from PDF, office documents, and other binary files), ledger totals and currency amounts are normalised and compared, and requested items and exact-content requirements are checked structurally. A model verifier is available as a second opinion and is off by default. Only the failed steps are repaired, and repair is bounded — a maximum number of attempts per step and a maximum number of plan repairs.
7. **Human approval.** Before anything consequential goes live, one decision card is presented to the human. The gate carries the kind of action, a title, and the body of the change, and it fails closed on timeout: if nobody decides, the action does not happen. Approvals can also be given conversationally, by replying **approve** or **reject** on WhatsApp or Slack, and pre-approval gates exist for actions that should be cleared in advance.
8. **Live execution.** Only the approved portion of the plan runs live. It is verified again afterwards, and on failure the reversible part of the run is rolled back. A run report and formatting of run statistics are produced at the end, along with a delivery summary and delivery of the result back to the surface you started the run on.
9. **Learn.** The completed DAG is stored in a file-based DAG library, and skills are recorded in the skill library with their lifecycle state. The next similar goal is matched against stored experience by a similarity threshold, then adapted rather than replayed: nodes are generalised and re-instantiated for the new goal, tools and skills are re-checked for the new goal, stored DAGs can be adapted, composed, or combined. An idle learn cycle can consolidate the skill library on its own, and a governor caps model calls, tokens, and learns per conversation and per day — the governor is file-based and fails closed.

## Installation and setup

Prerequisites (as documented for this project): **Python 3.12+** on **Ubuntu 22.04**, with Docker if you want the Docker sandbox backend, and an account with your chosen model provider(s) — Baseten for the agentic model, and Modal if you use the remote sandbox or the decision model. Ollama is used in the configured setup to serve a local chat model for the front-end conversation.

```sh
# 1. Install everything Aidon needs
./setup.sh

# 2. Fill in your own endpoint, key, and model name
$EDITOR "$AIDON_HOME/.env"

# 3. Start the WebUI (http://127.0.0.1:8765/)
./launch.sh
```

Configuration is loaded from the environment and from a `.env` file under the Aidon home directory. `Config` creates and ensures that home, and derives the working directory and library directory used during runs. Model choice, chat model, decision model, memory backend (`AIDON_MEMORY_BACKEND` can force a backend), sandbox backend, and integration credentials live in that configuration.

**Models in the current design**

- **Muse Spark Open** (Baseten API) — the reasoning engine: goal understanding, interviewing, DAG construction, recall and adaptation, repair, verification. Lightweight phases may use a fast model tier to keep costs down.
- **Muse Image 1.0** — optional image and diagram generation/editing, called as a tool, approval-gated and credit-aware.
- **Muse Voice Transcribe** — speech-to-text, so users can speak instead of typing.
- **SAM** — segmentation for video editing, via the Meta Model API Responses API.
- **Llama 3.2 via local Ollama** — handles the front-end conversational turns in the configured setup, using Ollama's native chat API.
- **Clef 9B (served by Modal)** — compact routing and ranking decisions, including intent routing and workflow selection.
- **EmbeddingGemma 2** (`google/embeddinggemma-2`) — loaded locally through Sentence Transformers and PyTorch to embed text and images.

The client layer is pluggable: `ModelClient` is one interface with an HTTP (OpenAI-style) implementation, a native-chat implementation for Ollama, a Meta Model API client, and a fake client for testing. Memory can use SQLite with optional FAISS indexes, or Qdrant, and falls back between them; an in-memory store exists for ephemeral use.

## Usage

Give Aidon a goal on any surface it accepts — the WebUI, WhatsApp, Slack, or the command line — then answer its questions and approve the decision card.

```sh
./launch.sh                      # WebUI at http://127.0.0.1:8765/
./launch.sh --cli                # conversational command-line chat
./launch.sh goal "Plan a dinner for two"

# the same thing, straight from Python:
python -m src.system.main goal "Plan a dinner for two"
```

- **Chat, WhatsApp, or Slack** — the same conversational flow works on all of them. Ask mode is the guided interview that ends in a verified spec before planning; the default is Plan mode. Approvals can be answered by replying `approve` or `reject`.
- **Attached spec sheet** — if you already know the requirements, attach a spec sheet instead of being interviewed, and Aidon parses and verifies it and proceeds.
- **After you send the goal**: Aidon chooses a mode, recalls and researches, builds the DAG, runs it in the sandbox, verifies with code, repairs only what failed, and then shows you one decision card before any live action. Approve to let approved work go live; reject or let the timeout pass and it stays in the sandbox. A run report and delivery summary follow.
- **Other entry points** — a v1 HTTP API, an MCP server/client interface, triggers and a scheduler loop, and run-control and tracing modules are part of the interface group, so goals can also be started from outside the interactive surfaces.

## Key features

- **Natural language and interview as input.** Goals are expressed in plain language; the interview fills in missing details in chat, and the resulting specification is verified by code before it is planned. Voice in is supported by transcription.
- **DAG workflows.** Plans are graphs with dependencies, deliverables, and acceptance criteria, which lets Aidon know what depends on what and what "done" means per step. The DAG can be validated, executed sequentially or in parallel, and resumed from crash checkpoints; a file-based DAG library backs the WebUI DAG editor.
- **Adaptive recall instead of repeated planning.** Successful workflows are saved and matched to similar goals, then adapted (with stored DAGs able to be composed or combined), reducing repeated planning work, tokens, and calls.
- **Sandboxed execution with a choice of backends.** Modal remote sandbox, Docker, Bubblewrap, plain subprocess, or a VM over SSH, with resource limits and explicit reporting when isolation is unavailable.
- **Evidence-based verification.** Deliverables are read and checked by code, with optional model second opinion, bounded repair of failed steps only, and rollback for reversible work.
- **Human-in-the-loop approval.** One fail-closed decision card gates live actions, over the WebUI, CLI, WhatsApp, or Slack.
- **Aidon grows its own tools.** A tool plugin is a directory with a manifest and module files; it is preflighted, tested in the sandbox, scanned for unsafe patterns, and adopted only on human approval — after which its tools are usable immediately in the current run and in every later goal. Skills move through a **candidate → validated → trusted** lifecycle, and only trusted skills enter plan prompts.
- **Local memory.** Local vector stores (SQLite + FAISS, or Qdrant) with hybrid dense and sparse retrieval, episodic and knowledge collections, conversation context, retention and pruning, promotion of durable items, and redaction support.
- **Governed budgets and observation.** A file-based governor caps model calls, tokens, and learns per conversation and per day and fails closed; budgets, metrics, and trace modules track a run.
- **Capabilities and integrations.** The `src/capabilities/` group covers search, voice/audio, Gmail and email, GitHub tools, image generation, charts, documents and export, video processing with FFmpeg and Pillow, SAM segmentation, webcam, computer-use and X11 driving, Unity, and Playwright MCP for browser automation; `src/social/` covers one-way publishing to Threads and Instagram plus YouTube search, metadata, and transcripts. Each of these needs its own configuration or credentials when you use it.

## Where the code lives

`src/system/` — configuration, the model client, runtime helpers, and `main.py`, the entry point. `src/agentic/` — the goal loop, interview and spec, planning, DAG work, execution and verification, budgets, trace. `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control. `src/capabilities/` — sandbox and execution, tools, plugins and skills, search, voice, image, video, and integrations. `src/memory/` — stores, embeddings, memory framework, knowledge, experience, redaction. `src/social/` — publishing and YouTube. `docker/` and `compose.yaml` — container build and Compose profiles (standard, development, desktop, clean-home).

## Known limits

Aidon was built in a ten-day hackathon and is honest about what is unfinished. Procedural 3D game-asset generation is partial: cube, sphere, and cylinder primitives exist, but an arbitrary crate, chair, or sword does not yet produce a usable mesh. Live tools exist individually; a dedicated live toolset as its own subsystem does not. Plan, ledger, and deliverable agreement is checked by code today but not yet enforced through a canonical plan format with a cross-file validator.

## Further reading

`docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md` cover the four showcased capabilities, setup, configuration, usage, trust boundaries, architecture, and what is built versus planned.