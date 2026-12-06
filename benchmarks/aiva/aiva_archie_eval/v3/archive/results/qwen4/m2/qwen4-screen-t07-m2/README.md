# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an experimental, self-hosted AI agent that takes one goal from a person in plain language and carries it through to a completed, verified result. You do not write a prompt chain or script the steps: you say what you want, and Aidon works out the workflow, builds or adopts the tools it needs, tests them in a sandbox, shows you a decision card before anything goes live, and keeps what it learned so the next similar goal starts further along.

It exists because a lot of people want to use AI for complex, multi-step tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon's answer is to let the AI figure out the workflow for its user's goal while spending as little time and as few tokens as possible.

Aidon was built from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). It is still under active development: some planned agentic capabilities are not implemented yet, and components are still being tested as features are added.

Aidon has no central Aidon-hosted service. You run the app and its web UI on your own computer or server, and local model, memory, and sandbox choices keep their data on that machine.

## How it works

A run begins when a goal reaches `src/system/main.py`, the command-line entry point. It loads configuration from the environment and `$AIDON_HOME/.env`, builds a model client, a memory instance, a budget governor, a sandbox, and a tool registry, and hands the goal to the goal loop in `src/agentic/loop.py`. From there the run moves through the stages below.

**Choose a mode.** Plan mode is the default: Aidon plans and executes without a long back-and-forth. Ask mode runs a guided interview (`src/agentic/interview.py`) that fills in missing details in conversation and turns the answers into a verified specification (`src/agentic/spec.py`), which can be rendered as a Markdown spec sheet. You can also attach a spec sheet to supply the requirements directly, or run straight through in Execute mode.

**Research and recall.** Before or during planning, Aidon can gather real sources with the researcher in `src/agentic/research.py` — fetched pages, an allowlist, cached results, and an optional deep-research path — and it recalls from its own memory: past episodes and knowledge, retrieved with hybrid dense/sparse search. Facts are only used when a source excerpt actually contains them, rather than being asserted by the model.

**Plan.** The planner produces steps with deliverables and acceptance criteria, structured as a directed acyclic graph rather than a loose list (`src/agentic/dag.py`, `src/agentic/dag_store.py`). The graph records what depends on what and what "done" means for each step, and can be validated, topologically ordered, and converted into plan steps. If a similar past workflow exists, Aidon recalls it and adapts it to the new goal instead of planning from scratch (`src/agentic/adapt.py`). Compact routing, ranking, and workflow-selection decisions are handled by the configured decision model.

**Sandbox.** Work runs in an isolated working directory before anything is live (`src/capabilities/sandbox.py`), with resource limits and a selectable backend: a Modal remote sandbox, Docker, a local subprocess, or a VM you reach over SSH. The DAG executor runs nodes and checkpoints progress so a run can resume (`src/agentic/dag_executor.py`), and the plan coordinator in `src/agentic/plan_run.py` drives step execution, retries, and repair. Verification is done by code — `src/agentic/verify.py` reads deliverables and checks criteria against what is actually in the working directory, with an optional model second opinion that is off by default. Only failed steps are repaired, and only up to a bounded number of attempts.

**Approve (you).** No consequential action goes live without a human decision. The approval gate (`src/interface/approval.py`) presents one decision card with a title and body and waits; if it times out, it fails closed, meaning nothing is approved by default. The same approvals can be given by replying `approve` or `reject` on WhatsApp or Slack.

**Live.** Only the actions you approved are executed. Aidon verifies the result and rolls back on failure when the plan is reversible.

**Learn.** The completed DAG is saved to the DAG library, new tools and skills are recorded with their lifecycle state, and conversation memory is retained. The next similar goal recalls and adapts what already exists instead of re-planning, which saves tokens and model calls. An idle learn cycle can consolidate the skill library when nothing else is running.

Throughout the run, a governor caps model calls, tokens, and learns per conversation, and a trace records what happened. Results are summarized and delivered back on the surface the goal came from.

## Installation and setup

**What you need**

- Python 3.12+ (Ubuntu 22.04 is the reference environment)
- A model endpoint, API key, and model name for the agentic model (Muse Spark Open, served from the Baseten API)
- Optional, depending on what you use: Docker or Modal for sandboxing, a local Ollama serving Llama 3.2 for the front-end chat, a memory backend (SQLite + FAISS, or Qdrant), Tavily or SearXNG for web search, Fish Audio for speech output, and the YouTube Data, Gmail, or Slack APIs for those features

**Setup and launch**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env

./launch.sh                              # WebUI at http://127.0.0.1:8765/
./launch.sh --cli                        # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also start a run directly from Python:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

Configuration is loaded from the environment and from `.env` in your Aidon home directory, which the app creates if it is missing. Model choice, memory backend (`AIDON_MEMORY_BACKEND` forces SQLite+FAISS, SQLite, or Qdrant), sandbox backend, and integration credentials are all set there. Keys stay in your local configuration, outside this repository. A `compose.yaml` is provided with standard, development, desktop, and clean-home profiles if you prefer to run Aidon in Docker.

If you select Modal as the sandbox, the configured workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to those providers.

## Usage

You can talk to Aidon on three surfaces, and the same conversation works on each:

- **WebUI** — open `http://127.0.0.1:8765/` after `./launch.sh`
- **Messaging** — WhatsApp or Slack
- **Command line** — `./launch.sh --cli` for a conversation, or `./launch.sh goal "..."` for a single goal

```sh
./launch.sh --cli
./launch.sh goal "Research three vendors and write a comparison sheet"
```

After you send a goal, Aidon picks its mode and either starts planning or asks you a short set of questions to produce a verified spec. It then researches and recalls, builds a DAG plan, runs the work in the sandbox, and verifies the deliverables by code. When a step needs to do something live, you get one approval card — approve it, reject it, or let it time out (nothing happens on timeout). Approved work executes, is verified, and rolls back on failure if it is reversible. When the run finishes you get a summary of what was produced, and the workflow is saved so a similar goal later can reuse and adapt it.

## Key features

- **Natural language and interview as input.** State a goal in plain language; in Ask mode Aidon interviews you to fill gaps and produces a verified spec before planning. An attached spec sheet can supply requirements instead.
- **Plans as DAGs.** Steps carry dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means per step.
- **Workflow recall and adaptation.** Successful workflows are saved to a DAG library and can be recalled and adapted to similar goals, reducing repeated planning work.
- **Self-built tools and skills.** Aidon can draft tools and plugins, test them in the sandbox, scan them for unsafe patterns, and adopt them only on human approval; adopted tools are usable immediately in the current run and in later goals. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Human-in-the-loop approval.** One decision card before any live action, fail-closed on timeout, with approvals also possible by replying on WhatsApp or Slack.
- **Sandboxed, verified execution.** Modal sandbox, Docker, subprocess, or SSH to your own VM, plus code-based verification with optional model review, bounded repair of failed steps, and rollback.
- **Sourced research.** Web and video research that keeps facts tied to source excerpts, with caching and an optional deep-research path.
- **Local memory and knowledge.** SQLite with optional FAISS indexes, or Qdrant, with embeddings from EmbeddingGemma 2, hybrid retrieval, retention and pruning, and redaction.
- **Voice and image models as tools.** Speech-to-text via Muse Voice Transcribe, text-to-speech via Fish Audio, image generation and editing via Muse Image 1.0 (approval-gated), and SAM segmentation for video editing.
- **Budgets, trace, and run control.** Per-conversation caps on calls, tokens, and learns; checkpointed execution and resume; and a trace of the run.
- **Broad capability modules.** The `src/capabilities/` group covers sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP browser automation, SAM, and video. `src/social/` provides one-way publishing to Threads and Instagram plus YouTube search, metadata, and transcripts. These integrations need their own local configuration or credentials.
- **Interfaces beyond chat.** A v1 API, MCP server and client, triggers, and a scheduler loop are available for driving Aidon from other systems.

## Where the code lives

Code is grouped under `src/`, not flat:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/agentic/` — the goal loop, DAG, adaptation, interview, planning, verification, budgets, trace, and research
- `src/memory/` — memory stores, embeddings, knowledge base, experience, entity graph, redaction
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, and the capability modules listed above
- `src/social/` — social publishing and YouTube utilities
- `docker/` and `compose.yaml` — container build and launch profiles

## Notes

Aidon is experimental. It was built over a ten-day hackathon, and not all planned agentic capabilities are implemented. Items listed as post-hackathon direction are ideas, not shipped features.

## Guides

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — what is built, what is not built yet