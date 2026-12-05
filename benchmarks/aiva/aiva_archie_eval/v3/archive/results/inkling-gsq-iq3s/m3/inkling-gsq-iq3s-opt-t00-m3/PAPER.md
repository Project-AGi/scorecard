# Aidon: Safe, Verifiable Goal Execution for Autonomous Agents

## Abstract

Aidon is an autonomous AI agent designed to take a single natural-language goal and carry it through planning, sandboxed execution, verification, human approval, and learning. Built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), Aidon targets people who want to accomplish complex tasks with AI but do not know how to write effective prompts or guide an agent through the necessary steps. Given a goal in chat, on WhatsApp or Slack, or on the command line, Aidon chooses a mode (Plan by default, Ask for a guided interview that produces a verified spec, or Execute), researches and recalls relevant past work, constructs a plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria, executes the plan in an isolated sandbox, verifies results by code (with an optional model second opinion, off by default), repairs only failed steps (at most 3 attempts), and pauses for a human approval card before any live action — failing closed on timeout. Successful workflows are persisted as DAGs and can be recalled and adapted to similar goals, reducing repeated planning work. Aidon uses Meta models (Muse Spark Open for agentic reasoning, Muse Image 1.0 for images, Muse Voice Transcribe for speech-to-text) alongside supporting infrastructure: local Ollama-served Llama 3.2 for front-end chat, a Clef 9B decision model, EmbeddingGemma 2 embeddings with SQLite+FAISS or Qdrant memory, Fish Audio text-to-speech, and Modal for sandbox and inference hosting. This paper describes Aidon's architecture, pipeline, and capabilities as evidenced by the pinned snapshot of the repository.

## Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this gap by letting the agent itself figure out the workflow for completing a user's goal, while using as little time and tokens as possible. The agent is designed so that autonomy never outruns its owner's consent: nothing unproven goes live. Work runs in a sandbox first, is verified by code, and only failed steps are repaired; the approval card itself fails closed on timeout.

The project showcases four capabilities:

1. **Human natural language and interview as source input** — goals in plain natural language, with an interview mode that fills in missing details, so non-technical users can drive the agent by talking to it. Plan mode is the default; Ask mode produces a verified spec before planning; an attached spec sheet can also provide requirements; Execute mode runs straight through. The same conversation works in chat, on WhatsApp or Slack, or on the command line.
2. **Grows its own capabilities with tools/skills creation** — drafting, sandbox-testing, and adopting tools and skills that plug into agentic workflows, including niche ones tailored to a user's own task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
3. **Keeps a human in the loop for decision** — every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Approvals can be given by replying approve or reject on WhatsApp or Slack.
4. **DAG graph generation of workflows after successful runs** — plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

## Related Work

Aidon sits in the broad family of autonomous agent systems that combine language models with tools, memory, and execution. Related approaches include ReAct-style interleaved reasoning and acting, plan-and-execute pipelines that separate planning from execution, tool-use agents that call external functions, and memory-augmented agents that recall past episodes. Aidon's distinguishing features, as evidenced by the snapshot, are: (a) plans represented as DAGs rather than loose lists, with explicit dependencies, deliverables, and acceptance criteria; (b) a sandbox-first execution model with code-based verification and bounded repair; (c) a fail-closed human approval gate before live actions; (d) a skill lifecycle (candidate → validated → trusted) gating what enters plan prompts; and (e) workflow recall and adaptation, where a saved DAG is adapted to a new goal rather than replayed blindly. Aidon is not a general-purpose coding assistant or a single-purpose tool; it is a goal-execution agent with safety and verification as first-class concerns. The snapshot does not provide quantitative comparisons against other systems, so no such claims are made here.

## Method / Architecture

Aidon's code lives in `src/`, grouped into `system/` (config, model client, entry point), `memory/` (SQLite+FAISS and Qdrant stores, embeddings, application records, entity graph, KB, experience, redaction), `agentic/` (goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research), `interface/` (WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control), `capabilities/` (sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video), and `social/` (one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts).

### The goal-execution pipeline

The pipeline runs from the user's goal to completion, in the following order:

1. **Mode selection.** The user gives a goal in plain language via chat, WhatsApp, Slack, or the command line. Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified spec (`InterviewRunner`, `Spec`, `parse_spec_sheet`, `spec_sheet`); an attached spec sheet can also provide requirements; Execute mode runs straight through. The interview produces a spec sheet that is saved and verified before planning.
2. **Research and recall.** The agent performs web search and YouTube research (`Researcher`, `ResearchReport`, `Source`), plus hybrid recall over past episodes and knowledge. Facts are used only if a source excerpt contains them — research is evidence, not model assertion. Memory recall combines dense and sparse retrieval (`Memory.recall_both`, hybrid ranking in `stores.py`).
3. **Plan construction.** The agent constructs a plan as a DAG of steps with dependencies, deliverables, and acceptance criteria (`DAG`, `DAGNode`, `dag_from_experience`, `adapt_dag`, `compose_dags`, `combine_dags`). Plans are validated (`validate`, `validate_strict`, `topological_order`, `compute_levels`) and converted to plan steps (`to_plan_steps`). Research replanning is supported (`_research_and_replan`).
4. **Sandbox execution.** The plan executes in an isolated workdir via `Sandbox` (Modal Sandbox, Docker, subprocess, or a VM over SSH; Bubblewrap for local execution). `DAGExecutor` runs the DAG with crash-resume checkpoints (`_checkpoint_key`, `_dag_fingerprint`, `partial_results`, `execute`, `execute_parallel`, `resume`). Tools are dispatched through `ToolRegistry` (`call`, `names`); the only tools the loop executes directly are sandbox tools.
5. **Verification.** Results are verified by code (`verify_plan`, `check_criterion`, `budget_currency_criteria`, `requested_shopping_item_criteria`, `requested_exact_content_criteria`, `read_deliverable`), with an optional model second opinion that is off by default. Failed steps are repaired at most 3 attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`).
6. **Human approval.** Every consequential action passes through `ApprovalGate` (`ask`, `Decision`) before going live. The approval card fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack.
7. **Live execution.** Only what was approved goes live; verification and rollback on failure.
8. **Learning.** Successful workflows are persisted as DAGs (`DagStore`, `learn`) and new skills are adopted (`PluginRegistry.adopt`, `LifecycleStore`), so the next similar goal reuses and adapts the workflow (`adapt_experience`, `adapt_tools_skills`, `instantiate_template`, `generalize_nodes`), reducing repeated planning work over time.

### Supporting components

- **Model client** (`model_client.py`): one interface (`ModelClient`) with `chat`, `chat_stream`, `chat_response`, backed by `HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, or `FakeClient`. `Message`, `ToolCall`, `ChatResponse`, and `estimate_tokens` support tool calls and token estimation.
- **Configuration** (`config.py`): `Config.load` from environment and `.env`, with `workdir`, `library_dir`, `ingest_path`, `ensure_home`.
- **Runtime** (`runtime.py`): construction helpers shared by CLI and service startup — `_make_governor`, `_make_memory`, `_make_web_researcher`, `make_deep_researcher`, `_run_sandbox`, `_run_workspace`, `_cli_gate`, `_scheduled_gate`, `_LazyMemory`.
- **Memory** (`memory.py`, `stores.py`): SQLite+FAISS preferred with Qdrant fallback (`make_store`), EmbeddingGemma 2 embeddings via `Embedder`/`HashEmbedder`, hybrid dense+sparse ranking (`_hybrid_search`, `_rrf`, `retention_rank`), retention/decay (`decay_score`, `should_prune`), entity graph, KB, experience, redaction.
- **Governor** (`governor.py`): file-based caps (`max_calls`, `max_tokens`, `max_learns`), fail closed.
- **Budgets, trace, metrics** (`budgets.py`, `trace.py`, `metrics.py`, `autonomy_metrics.py`, `elapsed.py`, `counting.py`): call/token budgets, run tracing, elapsed timing.
- **Swarm** (`swarm.py`): parallel workers for DAG execution (`resolve_parallel_workers`).
- **Interview and spec** (`interview.py`, `spec.py`, `capability_interview.py`, `intake.py`, `intake_schema.py`): guided interview, verified spec sheet, capability triage.
- **Plugins and skills** (`plugins.py`, `plugin_scan.py`, `plugin_runtime.py`, `plugin_generation.py`, `plugin_acceptance.py`, `skill_lifecycle.py`, `skill_library.py`, `skill_import.py`, `skill_test_backend.py`, `capability_hub.py`, `capability_registry.py`, `capability_lookup.py`, `tool_catalog.py`, `tool_discovery.py`): plugin preflight, scan for unsafe patterns, adoption gate, skill lifecycle, governor.
- **Interface** (`webui.py`, `messaging.py`, `whatsapp.py`, `slack_inbound.py`, `slack_polling.py`, `v1.py`, `mcp_server.py`, `mcp_client.py`, `triggers.py`, `scheduler_loop.py`, `run_control.py`, `approval.py`, `preapproval.py`, `preapproval_gate.py`): WebUI, messaging, v1 API, MCP, triggers, scheduler, approval.
- **Social** (`social.py`, `youtube.py`, `youtube_transcript.py`, `youtube_upload.py`): one-way social publishing (Threads, Instagram), YouTube search/metadata/transcripts.

### Models and infrastructure

- **Main agentic model:** Muse Spark Open (Baseten API) — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, verifying results. Lightweight phases can use a fast model tier.
- **Images:** Muse Image 1.0 — generates and edits images and diagrams, approval-gated and credit-aware.
- **Speech-to-text:** Muse Voice Transcribe — via a transcribe tool.
- **Front-end chat:** Llama 3.2 served locally through Ollama.
- **Decision model:** Clef 9B (Modal) — compact routing and ranking decisions, including intent routing and workflow selection.
- **Embeddings:** Google EmbeddingGemma 2 (`google/embeddinggemma-2`), loaded locally through Sentence Transformers and PyTorch.
- **Speech output:** Fish Audio