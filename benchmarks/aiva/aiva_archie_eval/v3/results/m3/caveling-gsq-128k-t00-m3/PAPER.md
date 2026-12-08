# Aidon: Safe, Verifiable Goal Execution for Autonomous Agents

## Abstract

Aidon is an autonomous AI agent designed to take a single natural-language goal and carry it through planning, sandboxed execution, verification, human approval, and learning. Built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), Aidon combines a reasoning model (Muse Spark Open, via Baseten) with a local front-end chat model (Llama 3.2 via Ollama), a decision model (Clef 9B), an embedding model (Google EmbeddingGemma 2), and supporting services (Modal sandbox/inference, SQLite+FAISS or Qdrant memory, Fish Audio TTS, Muse Image 1.0, Muse Voice Transcribe, SAM). Goals are expressed in chat, on WhatsApp or Slack, or on the command line; Plan mode is the default, with an Ask mode that interviews the user into a verified spec, and an Execute mode that runs straight through. Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts); a fail-closed approval card gates every consequential action. Successful workflows are persisted as DAGs and recalled/adapted to similar goals. This paper describes Aidon's architecture and pipeline as evidenced by the pinned snapshot; no benchmark numbers are reported in the snapshot.

## Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this gap by letting the agent itself figure out the workflow for a user's goal, using as little time and tokens as possible. The agent:

1. Chooses a mode — Plan (default), Ask (guided interview producing a verified spec), or Execute (straight through).
2. Researches and recalls — web search and YouTube, plus hybrid recall over past episodes and knowledge; facts are kept only if a source excerpt contains them.
3. Plans — steps, deliverables, and criteria as a DAG, not a loose list.
4. Sandboxes — execute in Modal Sandbox, Docker, subprocess, or a VM over SSH; verify by code (optional model second opinion, off by default); repair only failed steps, at most 3 attempts.
5. Approves — one decision card before any live action, fail-closed on timeout.
6. Goes live — execute only what was approved, verify, roll back on failure.
7. Learns — persist the DAG and new skills, so the next similar goal reuses and adapts.

The same conversation works in chat, on WhatsApp or Slack, or on the command line.

## Related Work

Aidon sits in the family of autonomous-agent systems that turn a high-level goal into a sequence of actions. Its distinguishing features, as described in the snapshot, are: (a) plans as DAGs with dependencies, deliverables, and acceptance criteria rather than loose step lists; (b) sandbox-first execution with code-based verification and bounded repair; (c) a human-in-the-loop approval gate that fails closed on timeout; (d) workflow recall and adaptation from past successful runs; and (e) tool/skill self-creation with a candidate → validated → trusted lifecycle. These are general design choices rather than claims of novelty over any specific prior system; the snapshot does not cite external papers.

## Method / Architecture

### Entry point and runtime

`src/system/main.py` is the command-line entry point (`python -m src.system.main goal "..."`). `src/system/config.py` loads configuration from the environment and `.env` (home directory, workdir, library dir, ingest path). `src/system/runtime.py` constructs shared runtime helpers: startup style, CLI/scheduled approval gates, web researcher, network availability, workspace/sandbox runners, deep researcher, governor, and a lazy memory handle. `src/system/model_client.py` provides one interface over any model: `ModelClient` with `chat`, `chat_stream`, and `chat_response`; implementations include `HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient` (Meta Model API), and `FakeClient` for testing.

### Goal loop

`src/agentic/loop.py` defines `GoalRunner`, the core orchestrator. It composes mixins: `CapabilityInterviewMixin`, `PlanExecutionMixin`, `PlanRunMixin`, `ToolDispatchMixin`, `RunFinalizationMixin`, `RunSupportMixin`, and `PlanningMixin`. The run flow:

1. **Mode selection** — Plan (default), Ask (interview), or Execute. `src/agentic/interview.py` (`InterviewRunner`) interviews the user in chat, not in cards, producing a verified spec; `src/agentic/spec.py` (`Spec`) models the spec, with `spec_sheet`/`spec_sheet_md` rendering and `parse_spec_sheet` parsing. An attached spec sheet can also provide requirements.
2. **Research and recall** — `src/agentic/research.py` (`Researcher`) fetches URLs and researches claims with sources (`Source`, `ResearchReport`); `src/agentic/deep_research.py` and `src/agentic/research_agents.py` support deeper research. Memory recall (`src/memory/memory.py`) provides hybrid recall over episodes and knowledge; facts are kept only if a source excerpt contains them.
3. **Planning** — `src/agentic/planning.py` (`PlanningMixin`) builds the plan (`_plan`), with research replanning (`_research_and_replan`) and failure-lesson notes (`_failure_lessons_note`). Plans are represented as DAGs (`src/agentic/dag.py`: `DAG`, `DAGNode`) with `validate`/`validate_strict`, `topological_order`, `to_plan_steps`, and `compute_levels`.
4. **Execution** — `src/agentic/dag_executor.py` (`DAGExecutor`) runs the DAG with crash-resume checkpoints (`execute`, `execute_parallel`, `resume`). `src/agentic/plan_run.py` (`PlanRunMixin._execute_plan`) coordinates plan-wide validation, repair, and execution. `src/agentic/verify.py` (`verify_plan`, `check_criterion`, `budget_currency_criteria`, `requested_shopping_item_criteria`, `requested_exact_content_criteria`) verifies deliverables by code — reading files, extracting PDF/office/binary text, checking currency totals and exact content. Failed steps are repaired at most 3 attempts (`MAX_ATTEMPTS`); plan repairs are bounded (`MAX_PLAN_REPAIRS`).
5. **Approval** — `src/interface/approval.py` (`ApprovalGate`, `Decision`) gates every consequential action; the card fails closed on timeout. Approvals can also be given by replying approve/reject on WhatsApp or Slack.
6. **Live** — execute only what was approved, verify, roll back on failure.
7. **Learn** — `src/agentic/dag_store.py` (`DagStore`) persists successful DAGs; `src/agentic/adapt.py` (`adapt_experience`, `adapt_tools_skills`, `instantiate_template`, `generalize_nodes`) adapts saved workflows to new goals; `src/agentic/learn_cycle.py` (`run_learn_cycle`) runs an idle self-improvement cycle over the skill library; `src/agentic/governor.py` (`Governor`) enforces file-based caps (calls, tokens, learns), fail closed.

### Tools, plugins, and skills

`src/capabilities/tools.py` (`ToolRegistry`, `Tool`, `ToolResult`) is the sandbox tool layer — the only tools the loop executes directly. `src/capabilities/plugins.py` (`PluginRegistry`, `Preflight`) handles tool/skill/plugin adoption: a plugin is a directory with a manifest and module files, tested in the sandbox first, scanned for unsafe patterns (`plugin_scan`), and adopted only on human approval; trusted skills enter plan prompts. `src/capabilities/skill_lifecycle.py` (`LifecycleStore`) tracks candidate → validated → trusted states with a governor. `src/capabilities/sandbox.py` (`Sandbox`) runs commands in an isolated workdir (Modal Sandbox, Docker, subprocess, or SSH VM), with resource limits and isolation checks.

### Memory

`src/memory/memory.py` (`Memory`) records and recalls episodes, knowledge, and conversation history; `src/memory/stores.py` provides `SQLiteStore`, `SQLiteFaissStore`, `QdrantStore`, and `InMemoryStore` with hybrid ranking (`retention_rank`, `_hybrid_search`, `_rrf`). `src/memory/embedder.py` provides EmbeddingGemma 2 embeddings (with hash fallback). Automatic backend selection preserves an existing/configured Qdrant store, otherwise prefers SQLite+FAISS, then Qdrant, then plain SQLite; `AIDON_MEMORY_BACKEND` forces a backend. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used otherwise.

### Interfaces

`src/interface/` covers WebUI, messaging (WhatsApp, Slack), v1 API, MCP, triggers, scheduler, approval, and run control. `src/social/` handles one-way social publishing (Threads, Instagram) and YouTube search/metadata/transcripts. `src/capabilities/` covers sandbox/execution, tools/plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video.

## Evaluation

The snapshot provides no benchmark numbers, accuracy figures, or speed claims. Aidon's demonstrated capabilities, as described in the README, are: natural-language goal input with interview-driven spec verification; tool/skill self-creation with sandbox testing and human approval; human-in-the-loop approval with fail-closed timeout; DAG-based planning with code verification and bounded repair; and workflow persistence/recall/adaptation. The README notes the project is experimental and under active development, with not all planned agentic capabilities implemented yet. No measured results are reported.

## Limitations

- Experimental status: built in 10 days during the hackathon; components are still being tested.
- Not all planned capabilities are implemented (README note).
- Future items not yet built: procedural 3D game-asset generation (cube/sphere/cylinder primitives exist; arbitrary crates/chairs/swords do not); a dedicated live toolset (individual live tools exist — YouTube, webcam — but no dedicated subsystem); a stronger sandbox backend (Tier-2 behind the isolation seam; bubblewrap remains default); deterministic plan validation (canonical plan format + cross-file validator); a biological simulation layer with fruit-fly connectome (open research question).
- No benchmark numbers, accuracy figures, or speed claims are reported in the snapshot.
- Memory backend selection is automatic and falls back through SQLite+FAISS → Qdrant → SQLite; sparse retrieval (FastEmbed/SPLADE) is optional.
- The demo video is marked "coming soon"; no demo metrics are given.

## Conclusion

Aidon is an experimental autonomous agent that turns a natural-language goal into a verified, sandboxed, human-approved workflow. Its core contribution is a pipeline that plans as a DAG, executes in isolation, verifies by code, gates live actions behind a fail-closed approval card, and learns by persisting and adapting successful workflows. The snapshot documents the architecture and design but reports no measured results; the system is under active development.

## References

- Aidon README (pinned snapshot, commit 5ecbbdec, 2026-11-04): project overview, four capabilities, models, supporting stack, layout, future items.
- Aidon source tree (`src/`): `src/system/` (config, model client, main), `src/memory/` (SQLite+FAISS/Qdrant stores, embedder, memory), `src/agentic/` (loop, planning, DAG, adapt, executor, verify, learn cycle, governor), `src/interface/` (approval, WebUI, messaging, v1 API, MCP), `src/capabilities/` (sandbox, tools, plugins, skill lifecycle), `src/social/` (Threads/Instagram, YouTube).
- Aidon core structure snapshot (v1 signatures, no bodies): `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, `src/interface/approval.py`.
- Aidon repository: OppaAI/Aidon (GitHub), Apache-2.0, experimental status.