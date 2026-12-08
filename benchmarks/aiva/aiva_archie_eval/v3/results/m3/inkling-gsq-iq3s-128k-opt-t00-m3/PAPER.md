# Aidon: Autonomous AI Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent designed to take a single natural-language goal and carry it through planning, sandboxed execution, verification, human approval, and learning. Built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), Aidon combines a reasoning model (Muse Spark Open, served via the Baseten API) with a supporting stack of local and cloud services: Llama 3.2 through Ollama for front-end chat, a Clef 9B decision model for routing, EmbeddingGemma 2 for dense embeddings, SQLite+FAISS or Qdrant for memory, Modal for remote sandbox execution, Fish Audio for text-to-speech, and Muse Image 1.0 and Muse Voice Transcribe for optional image and speech features. The agent represents plans as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria; executes work in an isolated sandbox; verifies results by code rather than by assertion; gates every consequential action behind a human approval card that fails closed on timeout; and persists successful workflows so that later similar goals can recall and adapt them. This paper describes Aidon's architecture, its goal-execution pipeline, its memory and capability systems, and its limitations, based solely on the pinned snapshot of the repository at commit 5ecbbdec.

## Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this gap by letting the agent itself figure out the workflow for a user's goal, while using as little time and tokens as possible. The user expresses a goal in plain language — in chat, on WhatsApp or Slack, or on the command line — and Aidon is responsible for the rest: choosing a mode, researching and recalling, planning as a DAG, executing in a sandbox, verifying, obtaining human approval, running live, and learning.

The four capabilities showcased for the hackathon are:

1. **Human natural language and interview as source input** — goals in plain natural language, with an optional guided interview (Ask mode) that turns chat answers into a verified spec before planning. Plan mode is the default; an attached spec sheet can also provide requirements; Execute mode runs straight through.
2. **Grows its own capabilities with tools/skills creation** — drafting, sandbox-testing, and adopting tools and skills that plug into agentic workflows. A tool plugin is a directory with a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
3. **Keeps a human in the loop for decision** — every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts); the approval card itself fails closed on timeout, and approvals can also be given by replying "approve" or "reject" on WhatsApp or Slack.
4. **DAG graph generation of workflows after successful runs** — plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

## Related Work

Aidon sits in the broad space of autonomous agents that take a high-level goal and decompose it into actions. Related approaches include plan-then-execute agents that generate a sequence of steps and run them, tool-augmented agents that call external tools and APIs, and memory-augmented agents that recall past episodes to avoid re-planning. Aidon's distinguishing features, as described in the snapshot, are: (a) plans as DAGs rather than loose lists, with explicit dependencies, deliverables, and acceptance criteria; (b) sandboxed execution with code-based verification and bounded repair (at most 3 attempts) rather than trusting model assertions; (c) a fail-closed human approval gate before any live action; (d) a skill lifecycle (candidate → validated → trusted) with only trusted skills entering plan prompts; and (e) workflow recall and adaptation, where a saved DAG is adapted to a new goal rather than replayed blindly. Aidon is not a single-model system: it combines a reasoning model, a decision model, an embedding model, a front-end chat model, and a supporting stack of services. The snapshot does not provide quantitative comparisons against other agent systems, so no such comparison is claimed here.

## Method / Architecture

Aidon's goal-execution pipeline, in order, from the user's goal to completion:

1. **Mode choice.** The user gives a goal in plain language (chat, WhatsApp, Slack, or CLI). Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified spec before planning; an attached spec sheet can also provide the requirements; Execute mode runs straight through. The interview produces a spec (a verified goal specification model with a Markdown sheet), and the spec can be parsed and verified before planning.
2. **Research and recall.** The agent performs web search and YouTube research, plus hybrid recall over past episodes and knowledge. Facts are only used if a source excerpt contains them — research is evidence-based, not model assertion.
3. **Plan.** The agent constructs a plan as a DAG of steps with dependencies, deliverables, and acceptance criteria — not a loose list. The plan is represented as a directed acyclic graph (`DAG`, `DAGNode`), with validation, topological ordering, and level computation. Eligible successful workflows are saved and can be recalled and adapted to similar goals.
4. **Sandbox.** The plan executes in an isolated workdir — Modal Sandbox, Docker, subprocess, or a VM over SSH — with resource limits (timeout, memory, nproc, file size, CPU seconds). The sandbox runs commands in an isolated workdir or says so loudly.
5. **Verify.** Results are verified by code (evidence, not assertion): deliverables are read and checked against acceptance criteria, including budget/currency criteria, shopping-item criteria, and exact-content criteria. An optional model second opinion exists but is off by default. Only failed steps are repaired, at most 3 attempts.
6. **Approve (you).** One decision card is shown before any live action. The approval gate fails closed on timeout. Approvals can also be given by replying "approve" or "reject" on WhatsApp or Slack.
7. **Live.** Only what was approved executes live, with verification and rollback on failure.
8. **Learn.** The DAG and new skills are persisted, so the next similar goal reuses and adapts the workflow, saving tokens and calls. Skills follow a candidate → validated → trusted lifecycle; only trusted skills enter plan prompts.

### Components

- **System layer** (`src/system/`): configuration loaded from environment and `.env`; a model client with one interface over any model (`ModelClient`, `HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, `FakeClient`); the CLI entry point (`main.py`); runtime construction helpers shared by CLI and service startup.
- **Agentic layer** (`src/agentic/`): the goal loop (`GoalRunner`), planning, DAG construction and adaptation, DAG execution with crash-resume checkpoints, plan execution and validation, verification, interview, spec, research, budgets, trace, swarm, validation, and more.
- **Memory layer** (`src/memory/`): SQLite+FAISS preferred with Qdrant fallback; EmbeddingGemma 2 embeddings; application records, entity graph, KB, experience, redaction; hybrid ranking (dense + sparse) with retention scoring and decay.
- **Capabilities layer** (`src/capabilities/`): sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video; plugin registry with preflight, scanning, and adoption gates; skill lifecycle with a governor.
- **Interface layer** (`src/interface/`): WebUI, messaging (WhatsApp, Slack), v1 API, MCP, triggers, scheduler, approval gate, run control.
- **Social layer** (`src/social/`): one-way social publishing (Threads and Instagram), plus YouTube search, metadata, and transcripts.

### Models and stack

- **Main agentic model:** Muse Spark Open (Baseten API) — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier.
- **Front-end chat:** Llama 3.2 via local Ollama.
- **Decision model:** Clef 9B (Modal) — compact routing and ranking decisions, including intent routing and workflow selection.
- **Embedding model:** Google EmbeddingGemma 2 (`google/embeddinggemma-2`), loaded locally through Sentence Transformers and PyTorch; SQLite+FAISS or Qdrant stores; optional FastEmbed/SPLADE sparse retrieval.
- **Images:** Muse Image 1.0 (generation approval-gated and credit-aware); **Speech-to-text:** Muse Voice Transcribe; **Segmentation:** SAM; **TTS:** Fish Audio.
- **Sandbox and inference hosting:** Modal (remote sandbox and Clef inference); local execution via Bubblewrap and Docker; SSH for a VM the owner already operates.
- **Optional integrations:** Tavily or SearXNG for web search; YouTube Data API, Gmail API, Slack API; Playwright MCP for browser automation; Three.js and three-vrm for the optional 3D avatar viewer; FFmpeg and Pillow for video and image processing.

## Evaluation

The snapshot provides no benchmark numbers, accuracy figures, or speed claims. What Aidon can do, described honestly from the snapshot:

- Accept a goal in plain natural language and carry it through planning, sandboxed execution, verification, approval, and learning, in chat, on WhatsApp or Slack, or on the command line.
- Interview the user (Ask mode) to fill in missing details and produce a verified spec before planning; an attached spec sheet can also provide requirements.
- Construct plans as DAGs with dependencies, deliverables, and acceptance criteria, and validate them before execution.
- Execute in an isolated sandbox (Modal, Docker, subprocess, or SSH VM) with resource limits, and verify results by code rather than by assertion.
- Repair only failed steps, at most 3 attempts, and fail closed on approval timeout.
- Draft, sandbox-test, scan, and adopt tools and skills on human approval; trusted skills enter plan prompts.
- Persist successful workflows and recall and adapt them to similar goals, reducing repeated planning work.
- Keep a human in the loop for every consequential action, with rollback on failure.

The snapshot does not report quantitative results (e.g., task success rates, token savings, or latency). The demo video is listed as "coming soon" and the project is marked experimental.

## Limitations

- Aidon is still under active development; it was built during a 10-day hackathon, and not all planned agentic capabilities are implemented yet.
- The snapshot lists future items that are not built: procedural 3D game-asset generation (cube, sphere, and cylinder primitives exist, but an arbitrary crate, chair, or sword gets no usable mesh yet); a dedicated live toolset (individual live tools exist — YouTube, webcam — but a dedicated live toolset as a subsystem does not yet); a stronger sandbox backend (Tier-2 backend behind the isolation seam, with bubblewrap staying default until probes say otherwise); deterministic plan validation (a canonical plan format plus a cross-file validator, so plan, ledger, and deliverables must agree by code before approval); and a biological simulation layer with fruit fly connectome (an open research question, not implemented).
- The demo video is not yet available ("coming soon").
- No quantitative evaluation is provided in the snapshot; all capability claims are qualitative.
- Aidon has no central Aidon-hosted service; the app and WebUI run on the owner's own computer or server, and integrations (Fish Audio, Gmail, Slack, Modal) send data to their providers.

## Conclusion

Aidon is an autonomous AI agent for safe, verifiable goal execution, built during the Meta Global AI Developer Hackathon. Its contribution is a pipeline that takes a plain-language goal and carries it through mode selection, research and recall, DAG planning, sandboxed execution, code-based verification, fail-closed human approval, live execution, and learning — with the agent growing its own tools and skills and recalling and adapting past workflows. The snapshot shows a working, experimental system with a clear architecture and a set of honest limitations, not a finished product.

## References

- Aidon repository (OppaAI/Aidon), pinned snapshot at commit 5ecbbdec, 2026-11-04 — README, source tree (`src/`), and core structure (signatures, no bodies).
- Aidon README — project overview, four hackathon capabilities, models, supporting stack, layout, and future items.
- Aidon source tree (`src/`, vendor/static excluded) — `src/system/`, `src/memory/`, `src/agentic/`, `src/interface/`, `src/capabilities/`, `src/social/`.
- Aidon core structure (v1 snapshot) — signatures of `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
- Aidon documentation (per README): FEATURES.md, INSTALLATION.md, CONFIGURATION.md, USAGE.md, SECURITY.md, ARCHITECTURE.md, ROADMAP.md.