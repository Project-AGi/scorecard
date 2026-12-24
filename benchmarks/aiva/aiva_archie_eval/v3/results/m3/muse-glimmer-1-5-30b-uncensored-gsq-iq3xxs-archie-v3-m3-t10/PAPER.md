# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent built to let a user state a goal in plain natural language and have the agent plan, execute, verify, and learn from the attempt. It was developed between October 26 and November 4, 2026, for the Meta Global AI Developer Hackathon, and is described in its repository as experimental and under active development.

Aidon accepts goals through chat, WhatsApp, Slack, or the command line. Plan mode is the default; Ask mode conducts a guided interview that produces a verified specification before planning, and Execute mode runs straight through. Aidon then researches and recalls relevant information, constructs a plan as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria, executes the plan in a sandbox, verifies results by code, repairs only failed steps, and obtains human approval before live actions. Successful workflows and skills are persisted so similar later goals can reuse and adapt them. The main agentic model is Muse Spark Open, served through Baseten; supporting models and services handle local chat, decision routing, embeddings and memory, speech, and images. No benchmark measurements are reported in the pinned snapshot.

## 1. Introduction

Many people want AI assistance for complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this gap by allowing users to express goals in natural language while the agent plans the workflow, builds capabilities it needs, and validates its work.

The contributions described in the snapshot are fourfold:

1. **Natural-language and interview input.** Users without programming or AI experience can drive the agent by talking to it. Plan mode is the default; Ask mode interviews the user to fill in missing details and produces a verified spec before planning.
2. **Self-created tools and skills.** Aidon drafts, sandbox-tests, and adopts tools and skills, including niche ones tailored to a user's task.
3. **Human-in-the-loop decisions.** Consequential actions pass through human review and approval before going live, with verification and rollback on failure.
4. **DAG-based learning.** Successful workflows are represented as DAGs and can be recalled and adapted to similar goals, reducing repeated planning work.

Aidon is presented as a single local application with no central Aidon-hosted service: the app and WebUI run on the user's own computer or server, with optional remote services such as Modal used when configured.

## 2. Related Work

Aidon belongs to the general class of autonomous agents that combine language-model reasoning, tool use, planning, memory, and execution environments. Within that class, some approaches emphasize free-form conversational interaction, others emphasize structured plans, and others emphasize sandboxed execution before effects are applied to the real environment.

Aidon distinguishes itself within the snapshot by combining these elements in one loop: an interview that can produce a verified specification, DAG plans rather than loose step lists, code-based verification in a sandbox, a fail-closed human approval step, and persistence of successful DAGs and skills for later reuse. The snapshot does not present a comparative study against other named agent systems, and this paper therefore makes no claim that Aidon outperforms any particular prior approach. Its related-work context is kept general and descriptive rather than citing specific benchmark results.

## 3. Method / Architecture

### 3.1 Entry and mode selection

A user gives Aidon a goal in plain language in chat, on WhatsApp or Slack, or on the command line. The entry point is `src/system/main.py`, with runtime construction shared by the CLI and service startup in `src/system/runtime.py`. Configuration is loaded from the environment and `.env` in `src/system/config.py`.

Aidon chooses a mode:

- **Plan mode** is the default.
- **Ask mode** performs a guided interview that turns chat answers into a verified spec. The interview is implemented in `src/agentic/interview.py`, and the verified specification model and Markdown spec-sheet parsing are in `src/agentic/spec.py`. An attached spec sheet can also provide the requirements.
- **Execute mode** runs straight through.

The same conversation works in chat, on WhatsApp or Slack, or on the command line.

### 3.2 Research and recall

Next, Aidon researches and recalls. Research includes web search and YouTube. The research implementation in `src/agentic/research.py` treats facts as requiring source excerpts, rather than model assertions alone. Recall is hybrid over past episodes and knowledge, drawing on the memory framework in `src/memory/memory.py` and its stores in `src/memory/stores.py`.

Memory uses embeddings and a vector store. In the configured setup, Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch, turns text and images into dense embedding vectors. SQLite stores memory points and metadata; optional FAISS CPU indexes dense vectors. With `qdrant`, Qdrant stores points under the Aidon home or at a configured server. Automatic selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS and falls back to Qdrant, then plain SQLite. The backend can be forced with `AIDON_MEMORY_BACKEND`. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is not enabled.

### 3.3 Planning as a DAG

Aidon then plans. Plans are steps, deliverables, and criteria, represented as a DAG, not a loose list. The adaptive DAG implementation is in `src/agentic/dag.py`, planning and research replanning in `src/agentic/planning.py`, and plan-wide validation, repair, and execution coordination in `src/agentic/plan_run.py`. The main goal loop is in `src/agentic/loop.py`, whose docstring summarizes the order as plan, execute in sandbox, verify, approve, learn.

The DAG representation records dependencies and acceptance criteria so the agent knows what depends on what and what "done" means for each step. Saved workflows can be adapted rather than replayed blindly, as implemented in `src/agentic/adapt.py`; DAG execution with crash-resume checkpoints is in `src/agentic/dag_executor.py`, and the file-based DAG library is in `src/agentic/dag_store.py`.

### 3.4 Sandbox execution and verification

Aidon executes the plan in a sandbox. Possible execution environments include Modal Sandbox, Docker, subprocess, or a VM over SSH. The sandbox implementation in `src/capabilities/sandbox.py` runs a command in an isolated workdir. Results are verified by code, implemented in `src/agentic/verify.py`, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.

### 3.5 Human approval

Before any live action, one decision card is presented for approval. The approval gate is in `src/interface/approval.py`. The card fails closed on timeout, so absence of a decision does not permit a live action. Approvals can also be given by replying approve or reject on WhatsApp or Slack. The human-in-the-loop design is intended so the agent's autonomy does not outrun its owner's consent, and nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired.

### 3.6 Live execution

Aidon executes only what was approved. After live execution, results are verified, with rollback on failure.

### 3.7 Learning

Finally, Aidon learns. It persists the DAG and new skills, so the next similar goal reuses and adapts them, saving tokens and calls. Eligible successful workflows are saved and can be recalled and adapted to similar goals. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts. The skill and plugin lifecycle is implemented in `src/capabilities/skill_lifecycle.py`, and an idle self-improvement cycle over the skill library is in `src/agentic/learn_cycle.py`.

### 3.8 Tools, plugins, and capabilities

Tools and skills are grown by Aidon itself. A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. The plugin system is implemented in `src/capabilities/plugins.py`, with scanning in `src/capabilities/plugin_scan.py`.

The capability layer in `src/capabilities/` includes sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video. The interface layer in `src/interface/` includes the WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control. The social layer in `src/social/` includes one-way social publishing to Threads and Instagram, plus YouTube search, metadata, and transcripts.

### 3.9 Models and supporting services

The main agentic model is Muse Spark Open, from the Baseten API. It handles goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down.

Other models and services are:

- **Front-end chat:** Local Ollama serving Llama 3.2 handles lightweight conversational turns.
- **Decision model:** Clef 9B, served through Modal, handles compact routing and ranking decisions, including intent routing and workflow selection.
- **Speech-to-text:** Muse Voice Transcribe, through a transcribe tool backed by Meta's transcription API.
- **Images:** Muse Image 1.0 generates and edits images and diagrams for workflows that need them; generation is approval-gated and credit-aware.
- **Segmentation, for video editing:** SAM, via the Meta Model API Responses API.
- **Speech output:** Fish Audio provides text-to-speech.
- **Other optional integrations:** Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API for their respective features; Playwright MCP for browser automation; Three.js and three-vrm for the optional 3D avatar viewer; FFmpeg and Pillow for video and image processing.

The model client in `src/system/model_client.py` provides one interface with multiple clients behind it, including HTTP, native, and Meta Model API clients.

## 4. Evaluation

The snapshot provides a functional description rather than a quantitative evaluation. It states what Aidon can do, but gives no benchmark numbers, accuracy figures, or speed claims. Accordingly, this paper reports no invented measurements.

From the snapshot, Aidon can:

- Accept goals in natural language through chat, WhatsApp, Slack, or the command line.
- Interview users in Ask mode to produce a verified spec, or accept an attached spec sheet.
- Research with web search and YouTube, and recall past episodes and knowledge using hybrid memory.
- Plan as a DAG with steps, deliverables, dependencies, and acceptance criteria.
- Execute in a sandbox (Modal Sandbox, Docker, subprocess, or VM over SSH), verify by code, and repair only failed steps, at most 3 attempts.
- Require human approval before live actions, fail closed on timeout, and accept approve/reject replies on WhatsApp or Slack.
- Verify live results and roll back on failure.
- Draft, sandbox-test, scan, and adopt new tools and plugins on human approval; move skills through candidate → validated → trusted, with only trusted skills entering plan prompts.
- Persist successful DAGs and skills for reuse and adaptation on similar goals.
- Use Muse Spark Open for agentic reasoning, Llama 3.2 via local Ollama for lightweight front-end chat, Clef 9B for decision routing, EmbeddingGemma 2 with SQLite+FAISS or Qdrant for memory, Muse Voice Transcribe for speech-to-text, Fish Audio for text-to-speech, Muse Image 1.0 for images, and SAM for video-editing segmentation.

The README describes a demo and a 3-minute demo video as coming soon, with a placeholder video ID still to be replaced. No results from that demo are reported in the pinned snapshot, so no performance conclusions are drawn here.

## 5. Limitations

Aidon is experimental and under active development. The README notes that not all planned agentic capabilities are implemented yet, and that components continue to be tested as more features are added and deployed.

Several future items are explicitly ideas only, not in the repository:

1. **Procedural 3D game-asset generation.** Cube, sphere, and cylinder primitives exist; a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet.
2. **Dedicated live toolset.** Individual live tools exist (YouTube, webcam); a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet exist.
3. **Stronger sandbox backend.** A Tier-2 backend behind the isolation seam is a spike; bubblewrap stays default until probes say otherwise.
4. **Deterministic plan validation.** A canonical plan format plus a cross-file validator, so plan, ledger, and deliverables must agree by code before approval, is not yet implemented.
5. **Biological Simulation Layer with fruit fly connectome.** This is a long-term open research direction, not a built component.

Other limits follow from the design described: live actions depend on human approval, so Aidon is not fully autonomous in effect; optional integrations require their own local configuration or credentials; if Modal is selected, the configured sandbox workdir is sent to Modal; and integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers. The pinned snapshot also reports no quantitative evaluation, so effectiveness, accuracy, latency, and token savings are not measured here.

## 6. Conclusion

Aidon is a compact, hackathon-built autonomous agent whose central idea is to turn a plain-language goal into a verified DAG, test it in a sandbox, obtain human approval before live effects, and learn from successful runs. Its snapshot shows a complete intended loop — mode selection, interview or spec, research and recall, DAG planning, sandbox execution and code verification, fail-closed approval, live execution with rollback, and persistence of DAGs and skills — supported by Muse Spark Open, Llama 3.2, Clef 9B, EmbeddingGemma 2, and a SQLite+FAISS/Qdrant memory store. The remaining work is implementation and measurement: several planned capabilities are still future items, and the snapshot provides no benchmark numbers.

## References

- Aidon README, OppaAI/Aidon repository, pinned commit 5ecbbdec, 2026-11-04. Describes the four hackathon capabilities, the seven-step goal loop, models, supporting stack, layout, quickstart, and future items.
- Aidon source tree (`src/` layout), pinned snapshot. Lists the `agentic`, `capabilities`, `interface`, `memory`, `social`, and `system` groups.
- Aidon core structure (v1 snapshot — signatures, no bodies), pinned snapshot. Gives signatures for 24 flow-critical files, including `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
- Aidon documents referenced in the README: `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`.
- Aidon repository: https://github.com/OppaAI/Aidon