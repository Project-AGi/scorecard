# Aidon: Autonomous Goal Execution with Sandboxed Planning, Human Approval, and Learned Workflows

## Abstract

Aidon is an autonomous AI agent designed for safe, verifiable goal execution. Given a single goal in plain natural language — via chat, WhatsApp, Slack, or the command line — it chooses an execution mode (Plan by default, Ask for an interview-driven verified spec, or Execute straight through), researches and recalls prior work, compiles the goal into a directed acyclic graph (DAG) of steps with deliverables and acceptance criteria, executes in a sandbox (Modal Sandbox, Docker, subprocess, or SSH VM), verifies results by code, and pauses at a fail-closed human approval gate before any live action. Successful workflows are persisted and can be recalled and adapted to similar goals. Aidon uses Meta models (Muse Spark Open for agentic reasoning, Muse Image 1.0 for images, Muse Voice Transcribe for speech-to-text, SAM for segmentation) alongside supporting services: a local Ollama-served Llama 3.2 for front-end chat, a Clef 9B decision model, EmbeddingGemma 2 embeddings with SQLite+FAISS or Qdrant memory, Fish Audio for TTS, and Modal for sandbox and inference hosting. The project was built from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is marked experimental.

## Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon's premise is that the agent should itself figure out the workflow to complete the user's goal, using as little time and tokens as possible. It targets four hackathon capabilities: (1) human natural-language input and interview as source input; (2) growth of its own capabilities via tool/skill creation; (3) a human in the loop for decision; and (4) DAG graph generation of workflows after successful runs. All code in the repository was written from scratch during the hackathon; implementation is still under development.

## Related Work

Aidon sits in the family of LLM-driven autonomous agents that plan, execute tools, and verify results. Its design is closer to plan-and-execute agent systems with explicit verification and human-in-the-loop approval than to single-shot prompting. The snapshot does not provide comparative benchmarks or citations to external systems; related-work positioning here is qualitative and general. Aidon emphasizes verified specs (interview-driven), DAG-structured plans, sandboxed execution with code-based verification, and persisted DAG experience reuse, rather than end-to-end unconstrained autonomy.

## Method / Architecture

The goal-execution pipeline runs, in order, as follows:

1. **Entry and config.** `src/system/main.py` parses CLI arguments (`cli_parser`), constructs runtime helpers (`runtime.py`), and dispatches to the WebUI, messaging, or CLI chat paths. `Config` (`config.py`) loads environment and `.env` settings, defines the Aidon home, workdir, library, and ingest paths, and ensures the home exists. A single `ModelClient` interface (`model_client.py`) fronts multiple backends: `HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient` (`client_for_config`), plus `FakeClient` for testing. `Message`, `ToolCall`, `ChatResponse`, and `image_message`/`image_file_message` cover the message model, with `estimate_tokens` for budgeting.

2. **Modes and spec.** Plan mode is the default. Ask mode runs an interview (`interview.py`, `InterviewRunner`) that turns chat answers into a verified spec (`spec.py`, `Spec`: `verify`, `spec_sheet`, `spec_sheet_md`, `parse_spec_sheet`, `_parse_budget`). An attached spec sheet can also be loaded (`load_attached_spec`), and Execute mode runs straight through.

3. **Research and recall.** `research.py` (`Researcher`, `Source`, `ResearchReport`) fetches URLs, extracts facts with sources (facts only if a source excerpt contains them), and uses web search and YouTube plus hybrid recall over past episodes and knowledge (`memory.py`, `stores.py`). `deep_research.py` and `research_agents.py` provide deeper research; `research_cache.py` caches results.

4. **Planning.** `planning.py` (`PlanningMixin`) builds the plan (`_plan`), with fallbacks (`_fallback_image_edit_plan`), memory-query variants, research replanning (`_research_and_replan`), failure lessons, and skill context. Plans are structured as DAGs (`dag.py`, `DAG`, `DAGNode`): nodes with dependencies, deliverables, and acceptance criteria, with `validate`/`validate_strict`, `topological_order`, `to_plan_steps`, and `compute_levels`. `clef_dag.py` and `clef_router.py` support decision-model routing.

5. **Sandbox execution.** `sandbox.py` (`Sandbox`, `SandboxResult`) runs commands in an isolated workdir (Modal Sandbox, Docker, subprocess, or SSH VM), with resource limits (`_apply_resource_limits`, `_bwrap_argv`) and isolation checks (`isolated()`). `tools.py` (`ToolRegistry`, `Tool`, `ToolResult`) exposes the sandbox tools the loop executes directly. `plugin_runtime.py`, `plugins.py`, and `plugin_acceptance.py` handle tool/skill plugins: plugins are directories with manifest and module files, tested in the sandbox first, scanned for unsafe patterns (`plugin_scan.py`), and adopted only on human approval. `skill_lifecycle.py` (`LifecycleStore`) gives skills a candidate → validated → trusted lifecycle; only trusted skills enter plan prompts. `skill_library.py`, `skill_test_backend.py`, `acquisition_governor.py`, and `governor.py` (`Governor`, file-based caps, fail closed) govern acquisition and budgets.

6. **Execution, verification, repair.** `dag_executor.py` (`DAGExecutor`) runs the DAG with crash-resume checkpoints (`_checkpoint_key`, `_dag_fingerprint`, `partial_results`, `execute`, `execute_parallel`, `resume`). `plan_run.py` (`PlanRunMixin`, `_execute_plan`) coordinates plan-wide validation, repair, and execution. `verify.py` (`verify_plan`, `check_criterion`, `budget_currency_criteria`, `requested_shopping_item_criteria`, `requested_exact_content_criteria`, `read_deliverable`) verifies deliverables by code — extracting text from PDFs, office files, and binaries — with an optional model second opinion (`verifier_model.py`, off by default). Failed steps are repaired at most 3 attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS` in `run_types.py`). `critic.py`, `validator.py`, `clef_validate.py`, `plan_guard.py`, `image_guard.py`, and `cross_validate.py` add guards.

7. **Approval.** `approval.py` (`ApprovalGate`, `Decision`) is the single decision card before any live action; it fails closed on timeout and can be given via WhatsApp/Slack replies (`approve`/`reject`). `preapproval.py`, `preapproval_gate.py`, `run_control.py`, and `autonomy.py` manage pre-approval and run state.

8. **Live execution and learn.** After approval, `run_finalization.py` and `run_support.py` finalize the run; `learn_cycle.py` (`run_learn_cycle`) consolidates skills; `dag_store.py` (`DagStore`) persists eligible successful workflows (`learn`, `save`, `list_dags`, `get`, `delete`). `adapt.py` (`adapt_experience`, `adapt_tools_skills`, `generalize_nodes`, `instantiate_template`, `adapt_dag`, `compose_dags`, `combine_dags`) recalls and adapts past DAGs to similar goals; `semantic_router.py`, `router.py`, and `clef_router.py` route goals. Memory (`memory.py`, `stores.py`, `embedder.py`, `entity_graph.py`, `kb.py`, `experience.py`, `retention.py`, `scoring.py`, `recall_budget.py`) persists episodes and knowledge with hybrid ranking (dense + sparse), retention decay, and promotion to long-term memory.

9. **Interface.** The WebUI (`webui.py`, `webui_http.py`, `webui_data.py`, `webui_pages.py`, `webui_runs.py`, `webui_settings.py`, `webui_capabilities.py`, `webui_workflows.py`, `webui_labs.py`, `webui_studios.py`, `webui_messaging.py`, `webui_style.py`), messaging (`messaging.py`, `whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`, `reply_delivery.py`, `result_delivery.py`), v1 API (`v1.py`), MCP (`mcp_server.py`, `mcp_client.py`, `mcp_http.py`, `mcp_oauth.py`), triggers (`triggers.py`, `scheduler_loop.py`, `practice.py`, `practice_schedule.py`), and CLI (`repl.py`, `cli_inspect.py`, `cli_media.py`, `cli_webui.py`) provide the surfaces.

## Evaluation

The snapshot provides no benchmark numbers, accuracy figures, or speed claims. Aidon is marked experimental; the README notes that not all planned agentic capabilities are implemented yet. What the snapshot supports is qualitative: it can plan from natural language, interview for verified specs, execute in sandboxes, verify by code, gate live actions on human approval, and persist/reuse workflows. No quantitative evaluation is given in the snapshot.

## Limitations

- Implementation is experimental and incomplete (hackathon-built, October 26 – November 4, 2026).
- No quantitative evaluation in the snapshot.
- Sandbox isolation depends on the chosen backend (Modal, Docker, subprocess, SSH); isolation is best-effort, with `isolated()` checking whether the sandbox is isolated.
- Known gaps called out in the README: procedural 3D game-asset generation (only cube/sphere/cylinder primitives exist), a dedicated live toolset (individual live tools exist; a dedicated subsystem does not), a Tier-2 sandbox backend (spike), deterministic plan validation (canonical plan format + cross-file validator), and a biological simulation layer with fruit fly connectome (open research question).
- Memory backends: automatic selection preserves an existing/configured Qdrant store, otherwise prefers SQLite+FAISS, falls back to plain SQLite; embedding quality depends on the configured EmbeddingGemma 2 model.

## Conclusion

Aidon is a hackathon-built autonomous agent that plans goals as DAGs, executes them in a sandbox, verifies results by code, gates live actions on human approval, and learns reusable workflows. Its contribution is a coherent pipeline — natural-language intake, verified spec, research-backed planning, sandboxed execution with repair, fail-closed approval, and DAG reuse — rather than a new model or benchmark.

## References

- Aidon repository (OppaAI/Aidon), README and docs (FEATURES, INSTALLATION, CONFIGURATION, USAGE, SECURITY, ARCHITECTURE, ROADMAP).
- Aidon source tree (`src/`), pinned snapshot commit 5ecbbdec, 2026-11-04 — signatures only, no bodies.
- Aidon core structure snapshot: `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, `src/interface/approval.py`.