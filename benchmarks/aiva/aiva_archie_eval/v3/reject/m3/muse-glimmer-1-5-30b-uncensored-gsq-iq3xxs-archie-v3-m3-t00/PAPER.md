# Aidon: A Human-Gated, Verifiable Agent for Goal Execution

## Abstract

Aidon is an autonomous AI agent for safe, verifiable goal execution, built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026. A user gives Aidon a goal in plain natural language through chat, WhatsApp, Slack, or the command line. Aidon first chooses a mode: Plan mode by default, Ask mode for a guided interview that produces a verified specification, or Execute mode. It then researches and recalls relevant past episodes and knowledge, constructs a plan as a directed acyclic graph (DAG) of steps with deliverables and acceptance criteria, executes the plan in a sandbox, verifies results by code, repairs only failed steps, and asks a human to approve consequential live actions before they take effect. After approval, Aidon executes only what was approved, verifies again, and rolls back on failure. Successful workflows are persisted as DAGs and skills, so similar later goals can reuse and adapt them. Aidon grows its own capabilities by drafting, sandbox-testing, scanning, and human-approving tool plugins and skills. The snapshot describes an experimental system; it reports no benchmark numbers, accuracy figures, or speed claims.

## 1. Introduction

Many people want AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this gap by letting users express goals in natural language while the agent plans, builds capabilities it needs, and validates its work.

Aidon contributes a goal-execution pipeline in which planning is represented as a DAG rather than a loose list, work is first executed and verified in a sandbox, and a human decision gates live actions. It also contributes mechanisms for acquiring new tools and skills under human approval, and for persisting successful workflows for reuse on similar goals. The system is presented as experimental and under active development, built from scratch during a ten-day hackathon.

## 2. Related Work

Autonomous agents commonly combine a language model, tools, memory, and a planning loop. Some approaches emphasize free-form conversation, others emphasize structured plans, and others emphasize tool use without a separate human approval stage. Aidon relates to these approaches by combining natural-language input, structured DAG planning, sandbox execution, code-based verification, and human approval.

Aidon differs in emphasis rather than by claiming a new model architecture. Its main agentic reasoning uses Muse Spark Open, while lightweight front-end chat uses Llama 3.2 through local Ollama. Decision routing uses Clef 9B, and memory uses embeddings with SQLite, FAISS, or Qdrant. No comparison to specific prior papers is made in the snapshot, and no citations to real papers are invented here.

## 3. Method / Architecture

### 3.1 Entry and mode selection

A user gives Aidon a goal in plain language in chat, on WhatsApp or Slack, or on the command line. Plan mode is the default. Ask mode provides a guided interview that turns chat answers into a verified spec. An attached spec sheet can also provide requirements, or the run can proceed straight through in Execute mode. The WebUI is launched at `http://127.0.0.1:8765/` in the quickstart, and the command-line form is `python -m src.system.main goal "..."` or `./launch.sh goal "..."`.

### 3.2 Interview and specification

In Ask mode, an interview collects missing details in chat, not in cards, and produces a verified specification. The specification model supports conversion to and from dictionaries, verification, Markdown spec-sheet rendering, budget parsing, and parsing an attached spec sheet. This step precedes planning when an interview or spec sheet is used.

### 3.3 Research and recall

Aidon then researches and recalls. Research includes web search and YouTube, and facts are used only if a source excerpt contains them. Recall is hybrid over past episodes and knowledge. The memory framework stores points in SQLite with FAISS preferred, with Qdrant as a fallback, and supports episodic and knowledge collections, conversation history, summaries, retention, and promotion. Embeddings are produced by EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch; optional FastEmbed/SPLADE adds learned sparse retrieval, with keyword vectors used when it is not enabled.

### 3.4 Planning as a DAG

Aidon plans steps, deliverables, and acceptance criteria as a directed acyclic graph, not a loose list. The DAG representation supports adding, removing, modifying, and reordering nodes, validation, topological ordering, conversion to plan steps, and adaptation from saved experiences. Saved workflows can be recalled and adapted to similar goals rather than replayed blindly. Planning can also research and replan, and can incorporate failure lessons and trusted skills.

### 3.5 Sandbox execution and verification

The plan is executed in a sandbox: Modal Sandbox, Docker, subprocess, or on a VM over SSH, with Bubblewrap also supported for local execution. Results are verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts. The DAG executor supports crash-resume checkpoints and parallel execution. Verification checks deliverables against criteria, including budget and currency criteria, requested shopping items, and exact requested content, by reading deliverables rather than relying on assertion alone.

### 3.6 Human approval

Before any live action, one decision card asks for approval. The approval gate fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired.

### 3.7 Live execution

Aidon executes only what was approved, verifies again, and rolls back on failure. Live tools present in the snapshot include YouTube and webcam, among other capabilities such as email, GitHub, image generation, charts, documents, video, voice, Playwright MCP browser automation, and SAM segmentation for video editing.

### 3.8 Learning and capability growth

After a successful run, Aidon persists the DAG and new skills, so the next similar goal reuses and adapts them, saving tokens and calls. Eligible successful workflows are saved and can be recalled and adapted.

Tools and skills are grown as follows. A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate, validated, trusted lifecycle, and only trusted skills enter plan prompts.

### 3.9 Supporting components

The codebase is grouped under `src/system/` for configuration, model client, and entry point; `src/agentic/` for the goal loop, DAG, adaptation, interview, validation, budgets, trace, and research; `src/interface/` for WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control; `src/capabilities/` for sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video; `src/memory/` for stores, embeddings, knowledge base, experience, and redaction; and `src/social/` for one-way social publishing and YouTube search, metadata, and transcripts.

Models and services include Muse Spark Open from Baseten for reasoning, goal understanding, interviewing, plan and DAG construction, recall and adaptation, repair, and verification; Muse Image 1.0 for image generation and editing; Muse Voice Transcribe for speech-to-text; Llama 3.2 through local Ollama for front-end chat; Clef 9B for compact routing and ranking decisions; EmbeddingGemma 2 for embeddings; Fish Audio for text-to-speech; and Modal for remote sandbox and Clef inference hosting. Aidon has no central Aidon-hosted service; the app and WebUI run on the user's own computer or server.

## 4. Evaluation

The snapshot evaluates Aidon by describing what it can do, not by reporting measurements. It can accept goals in natural language through chat, WhatsApp, Slack, or the command line; interview users to fill in missing details; produce a verified spec; research with web search and YouTube; recall past episodes and knowledge; plan as a DAG; execute in a sandbox; verify by code; repair failed steps; obtain human approval before live actions; execute approved actions with verification and rollback; create and adopt tools and skills; and persist successful DAGs for reuse.

The snapshot contains modules named for benchmarking, evaluation, metrics, and autonomy metrics, but the pinned snapshot provides signatures rather than results. Therefore no benchmark numbers, accuracy figures, or speed claims are reported here. The demo video is described as coming soon, and the project status is experimental.

## 5. Limitations

Aidon is still under active development, built during a ten-day hackathon, and not all planned agentic capabilities are implemented yet. The roadmap distinguishes what is built from what is not built yet and what is post-hackathon, not built, and not demoed.

Future items listed as ideas only include procedural 3D game-asset generation, where cube, sphere, and cylinder primitives exist but an arbitrary crate, chair, or sword gets no usable mesh yet; a dedicated live toolset as a subsystem distinct from sandbox tools, where individual live tools exist but the dedicated subsystem does not yet; a stronger Tier-2 sandbox backend behind the isolation seam, with Bubblewrap staying default until probes say otherwise; deterministic plan validation using a canonical plan format and cross-file validator; and a Biological Simulation Layer with a fruit fly connectome, presented as a long-term open research question.

Other limits follow from the design: live actions require human approval, and the approval card fails closed on timeout; repair is limited to at most 3 attempts; optional integrations such as Tavily or SearXNG, YouTube Data API, Gmail API, Slack API, Playwright MCP, Three.js and three-vrm, FFmpeg, and Pillow require their own local configuration or credentials when used; and if Modal is selected, the configured sandbox workdir is sent to Modal, while integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers.

## 6. Conclusion

Aidon is an experimental autonomous agent that takes a natural-language goal, optionally interviews the user into a verified spec, researches and recalls, plans as a DAG, executes and verifies in a sandbox, obtains human approval before live actions, executes only approved work with rollback on failure, and learns by persisting DAGs and skills. Its distinctive emphasis is verifiability and human consent: plans have deliverables and acceptance criteria, verification is by code, and nothing unproven goes live.

## References

- Aidon README, pinned snapshot at commit `5ecbbdec`, 2026-11-04: project description, hackathon capabilities, quickstart, models, supporting stack, and layout.
- Aidon source tree (`src/`), pinned snapshot: layout of `src/system/`, `src/agentic/`, `src/interface/`, `src/capabilities/`, `src/memory/`, and `src/social/`.
- Aidon core structure (v1 snapshot, signatures, no bodies): signatures for `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
- Aidon repository: https://github.com/OppaAI/Aidon.
- Aidon documents referenced in the README: `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`.