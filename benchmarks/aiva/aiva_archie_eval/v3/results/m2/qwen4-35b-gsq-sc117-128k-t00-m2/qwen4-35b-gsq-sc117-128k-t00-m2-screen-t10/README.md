# Aidon

Aidon is an autonomous AI agent for **safe, verifiable goal execution**. You hand it one goal in plain language, and it figures out the workflow itself: it clarifies what you actually want, researches, builds a plan as a dependency graph, runs that plan in a sandbox, checks its own results with code, asks you to approve anything consequential, and then remembers the workflow so the next similar goal starts from work already done.

It exists to solve a simple problem: many people want AI to handle complex, multi-step tasks but don't know how to write effective prompts or steer an agent through the necessary steps. Aidon lets you describe the outcome and let the agent work out the method, using as little time and as few tokens as it can.

Aidon is written from scratch in Python and was built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). It is **experimental** and under active development — not all planned agentic capabilities are implemented yet. It is released under the Apache-2.0 license.

There is no central Aidon-hosted service: you run the app and its Web UI on your own computer or server, and local model, memory, and sandbox options keep their data on that machine. If you choose Modal for remote execution, the configured sandbox working directory is sent to Modal; individual integrations (for example Fish Audio, Gmail, or Slack) send whatever data that feature requires to its provider. Your keys stay in your local Aidon configuration, outside the repository.

## How it works: the goal-execution pipeline

A goal goes through the same pipeline whether you type it in a browser, message it on WhatsApp or Slack, or pass it on the command line. The entry point is `src/system/main.py`, which builds the runtime (configuration, memory, sandbox, governor, researcher) and starts the goal loop (`src/agentic/loop.py`, class `GoalRunner`).

1. **Mode selection.** Plan mode is the default: the agent plans and executes. Ask mode runs a guided interview in the conversation that turns your answers into a *verified spec* before planning. Alternatively you can attach a spec sheet to supply the requirements directly, or use Execute mode to run straight through.
2. **Interview and spec.** In Ask mode, the interview runner (`src/agentic/interview.py`) asks follow-up questions in chat and builds a `Spec` (`src/agentic/spec.py`) that can be verified before use; it can also prefill from an attached spec sheet or from a previous spec. The saved spec becomes the requirements the plan is written against.
3. **Memory recall.** Before planning, Aidon queries its own memory: hybrid retrieval over past episodes and stored knowledge, plus conversation history and context for the current conversation. Memory is EmbeddingGemma-2 embeddings over a local store — SQLite plus optional FAISS, with Qdrant as the alternative/fallback backend. The result is injected into planning as context, and the `Spec` and research output are attached to the run.
4. **Research.** If the goal needs external facts, Aidon researches with real sources: web search (Tavily or SearXNG, when configured) and YouTube, with the researcher (`src/agentic/research.py`) fetching pages so that a fact is reported only if a source excerpt actually contains it. Its output is carried into planning as a research report; a deeper research path is also available.
5. **Planning.** The planning stage produces the working plan: steps, deliverables, and acceptance criteria, assembled as a **directed acyclic graph (DAG)** rather than a loose list, so what depends on what is explicit and what "done" means is stated per step. The DAG (`src/agentic/dag.py`) validates itself, is ordered topologically, and can be edited node by node; failure lessons from past runs, recalled skills, and triage notes are fed into the plan, and research can trigger a replan (bounded by a re-plan limit).
6. **Sandbox execution and verification.** The plan is executed step by step through sandbox tools (`src/capabilities/tools.py`) in an isolated working directory. The sandbox (`src/capabilities/sandbox.py`) supports a Modal remote sandbox, Docker, local Bubblewrap, a subprocess, or a VM over SSH, with resource limits and optional network access; the `DAGExecutor` can run steps in parallel and checkpoints progress so a run can resume. Every step is then verified by code, not by assertion (`src/agentic/verify.py`): deliverables are read back from disk (including PDF, Office, and binary text extraction), and criteria such as budgets, currency totals, or required shopping items are checked against the produced files. An optional model verifier can give a second opinion, and is off by default.
7. **Repair.** Only the failed steps are repaired, not the whole plan, with retries capped at 3 attempts.
8. **Human approval.** Before any consequential live action, one decision card is presented through the approval gate (`src/interface/approval.py`) and you decide; on WhatsApp or Slack you can simply reply `approve` or `reject`. The card fails closed on timeout — no answer means no live action.
9. **Live execution.** Only what you approved is executed for real, verified again, and rolled back if it fails.
10. **Finalization and delivery.** The run is finalized into a report and result/summary delivery back on the surface you used, with run statistics, trace, and token/call accounting recorded along the way.
11. **Learning.** Eligible successful runs are persisted: the DAG is stored in a file-based DAG library (`src/agentic/dag_store.py`) and new skills are recorded. On a later similar goal, the saved workflow is retrieved by similarity, generalized, and re-instantiated for the new goal (`src/agentic/adapt.py`) instead of being replayed blindly, which saves planning work, tokens, and calls. An idle learn cycle (`src/agentic/learn_cycle.py`) consolidates the skill library when there is nothing to do.

Throughout the run, limits are enforced by a file-based `Governor` (caps on calls, tokens, and learns per conversation) that fails closed, and autonomy can be bounded per run.

Example of the high-level flow:

```
goal → [Plan | Ask (interview → verified spec) | Execute]
     → memory recall + research (sources required)
     → DAG plan (steps + deliverables + acceptance criteria)
     → sandbox execution → code verification → repair failed steps (≤3)
     → human approval card (fails closed) → live execution → rollback on failure
     → report/delivery → DAG + skills saved → reused for similar goals
```

## Installation and setup

**What you need**

- Python 3.12 or newer (Ubuntu 22.04 is the reference environment; NVIDIA acceleration is supported, not required).
- Docker (supported locally) and/or a Modal account if you want the remote sandbox.
- An API endpoint, key, and model name for your agentic model. The default setup uses **Muse Spark Open** for reasoning via the **Baseten** API, and the **Meta Model API** for the optional image, speech-to-text, and segmentation models.
- Optional supporting services, each needing its own configuration or credentials when used: local **Ollama** serving **Llama 3.2** for lightweight conversational turns, **Clef 9B** (served on Modal) for routing and ranking decisions, **Fish Audio** for speech output, **Tavily** or **SearXNG** for web search, and the YouTube, Gmail, Slack, and Playwright MCP integrations.

**Setup**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and from a `.env` file under the Aidon home (see `Config` in `src/system/config.py`), which also manages the working directory and library directory. Use `AIDON_MEMORY_BACKEND` to force a specific memory backend instead of automatic selection. Docker images and Compose profiles (standard, development, desktop, clean-home) live in `docker/` and `compose.yaml`; see `docs/INSTALLATION.md` and `docs/CONFIGURATION.md` for the detailed steps.

## Usage

**Giving Aidon a goal.** Any of the following surfaces works:

```sh
./launch.sh goal "Plan a dinner for two"   # one-shot goal
./launch.sh                                # WebUI at http://127.0.0.1:8765/
./launch.sh --cli                          # conversational CLI chat
python -m src.system.main goal "..."       # run it directly from source
```

You can also talk to the same agent over WhatsApp or Slack, or drive it programmatically through the v1 API and the MCP interface.

**What happens next.** Tell Aidon the outcome you want in ordinary language. In Plan mode it will recall what it knows, research anything it needs, and come back with a DAG plan you can inspect. In Ask mode it will ask you a short set of questions first and hand you a verified spec before planning; you can also paste or attach a spec sheet, or start from a saved one. Once you approve the plan, it executes in the sandbox, verifies the results against the acceptance criteria by code, and shows you a single decision card for the consequential actions. Reply `approve` (or `reject`) — on WhatsApp or Slack you do this by replying in the chat. After the run you get the deliverables and a report, and the workflow itself is saved for the next similar goal.

## Key features

- **Natural language and interview as input.** Goals are expressed in plain language; the interview turns chat answers into a verified spec, so no programming or prompt-engineering experience is needed. The same conversation works in chat, on WhatsApp or Slack, and on the CLI.
- **AIDON grows its own tools and skills.** A tool plugin is a directory with a manifest and module files. It is preflighted, tested in the sandbox, scanned for unsafe patterns (blocking patterns, size and name rules, secret patterns), and adopted only on human approval — after which its tools are usable immediately in the current run and in every later run. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts; a governor caps learns per day.
- **Human-in-the-loop decisions.** Every consequential action passes an approval gate before going live, and the gate fails closed on timeout. Approvals can be given by replying `approve` or `reject` in chat.
- **Verification by code, with bounded repair.** Nothing unproven goes live: work runs in a sandbox first, results are checked against criteria by reading the actual deliverables, and only failed steps are repaired, at most 3 attempts. An optional model second opinion on verification is off by default. Rollback is applied when live execution fails.
- **DAG workflows that are reused and adapted.** Plans are DAGs with dependencies, deliverables, and acceptance criteria. Successful graphs are saved to a file-based DAG library (editable in the Web UI), and similar goals retrieve, generalize, and re-instantiate the stored workflow, reducing repeated planning.
- **Memory that supports the run.** Episodic and knowledge memory with dense, keyword, and optional learned-sparse hybrid search over SQLite/FAISS or Qdrant, plus an entity graph, knowledge base, conversation history and summaries, retention and pruning, redaction, and promotion of durable facts.
- **Sourced research.** Facts come from fetched source excerpts (web and YouTube) rather than model assertion, with a cached, allow-listed researcher.
- **Multimodal capabilities.** Optional image generation and editing (Muse Image 1.0, approval-gated and credit-aware), speech-to-text (Muse Voice Transcribe) and text-to-speech (Fish Audio), SAM segmentation for video editing, charts, documents, and video/image processing via FFmpeg and Pillow.
- **Cost and autonomy controls.** Per-conversation governor caps on calls, tokens, and learns; per-run budgets; execution can be confined in the sandbox with limited or no network.
- **Integration surface.** Web UI with runs, settings, messaging, and workflows pages; Slack and WhatsApp messaging; v1 API; MCP server and client (including OAuth); triggers and a scheduler loop; run control and result delivery; GitHub, Gmail, RSS, and social publishing helpers; a 3D avatar viewer (Three.js / three-vrm) is available as an optional component.

## Where to learn more

- `docs/FEATURES.md` — the four showcased capabilities and workflow diagrams
- `docs/INSTALLATION.md`, `docs/CONFIGURATION.md` — prerequisites, setup, models, `.env`, and the Aidon home
- `docs/USAGE.md` — the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, the v1 API, and MCP
- `docs/ARCHITECTURE.md` and `docs/SECURITY.md` — run order, components, storage, and trust boundaries
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon (including procedural 3D game-asset generation beyond primitives, a dedicated live toolset, a stronger sandbox backend spike, deterministic plan validation, and a bio-inspired simulation layer)