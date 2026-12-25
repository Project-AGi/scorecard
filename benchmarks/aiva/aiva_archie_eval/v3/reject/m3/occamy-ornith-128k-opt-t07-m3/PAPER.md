# Aidon: An Autonomous AI Agent for Safe, Verifiable Goal Execution with Adaptive DAG Workflows

## Abstract

Aidon is an autonomous AI agent designed to execute complex user goals expressed in natural language, from goal intake through planning, sandboxed execution, human approval, and live deployment. Built during the Meta Global AI Developer Hackathon (October 26–November 4, 2026), Aidon addresses the gap between user intent and multi-step AI orchestration: a user provides a single goal, and the agent researches, plans, builds missing capabilities, verifies its own work, and learns from past runs. The core execution pipeline is driven by a reasoning model (Muse Spark Open) that constructs directed acyclic graph (DAG) workflows with explicit deliverables and acceptance criteria. Execution occurs in isolated sandboxes (Modal, Docker, Bubblewrap, subprocess, or SSH VM), where failed steps are repaired by code verification with an optional model second opinion. A human approval gate with fail-closed timeout semantics stands between sandbox and live execution. Aidon grows its own tools and skills through a candidate→validated→trusted lifecycle gated by security scanning and human adoption. Memory combines SQLite, FAISS, and Qdrant for hybrid dense/sparse recall over episodic and knowledge stores. This paper describes Aidon's architecture and goal-execution flow as realized in the v1 codebase snapshot, grounded solely in the provided source tree and documentation.

## 1. Introduction

Many users wish to accomplish complex, multi-step tasks with AI but lack the skill to write effective prompts or guide an agent through the necessary sub-steps. Aidon addresses this by letting the agent itself infer the workflow required to complete a user's goal, minimizing time and token usage. The user provides a goal in plain natural language through any supported interface—web UI, WhatsApp, Slack, or command line—and Aidon handles the remainder.

Aidon's contributions are fourfold, as showcased for the Meta Global AI Developer Hackathon:

1. **Natural language and interview as input.** Users drive the agent by talking or typing. In *Ask mode*, the agent interviews the user to produce a verified specification before planning; *Plan mode* (the default) proceeds directly; an attached spec sheet can also supply requirements.
2. **Self-expanding capabilities.** The agent drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows, including niche, user-specific ones. Tool plugins are directory-based, tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. Skills follow a candidate→validated→trusted lifecycle; only trusted skills enter plan prompts.
3. **Human-in-the-loop decision making.** Every consequential action passes through a human approval card before going live. The card fails closed on timeout. Work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most three attempts). Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.
4. **DAG workflow generation and reuse.** After a successful run, the plan is persisted as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are recalled and adapted to similar future goals, reducing repeated planning.

Aidon is intentionally deployment-local: there is no central Aidon-hosted service. The app and WebUI run on the user's own machine or server, and local model, memory, and sandbox options keep data on that machine.

## 2. Related Work

Aidon sits within the broader family of autonomous AI agent systems that seek to automate multi-step task completion. Like many agentic frameworks, it combines a large language model reasoning engine with tool use, memory, and a planning loop. However, Aidon's distinguishing emphasis is on *verifiability* and *human consent* at every consequential step: code-based verification of deliverables rather than model assertion alone, an isolated sandbox execution layer, and a fail-closed human approval gate separating sandbox work from live action.

Aidon also relates to work on *self-improving* or *self-modifying* agents that can create and adopt new capabilities. The plugin and skill lifecycle—sandbox test, security scan, human adoption, trusted-skill gating—corresponds to the general problem of safely expanding an agent's action space without introducing unsafe or unverified tools into the planning loop.

Finally, Aidon's use of DAG-structured plans (with dependencies and deliverables) rather than flat to-do lists relates to approaches that represent workflows as dependency graphs to enable parallel execution, checkpointed resume, and adaptation across similar goals. The adaptation mechanism—generalizing a past DAG's nodes and re-instantiating them for a new goal—aligns with the broader research direction of learning from experience to reduce repeated planning.

Aidon is distinct from, and does not incorporate, other named autonomous-agent systems; the following description is grounded entirely in the Aidon codebase snapshot.

## 3. Method / Architecture

Aidon's goal-execution pipeline proceeds in ordered stages from the user's goal to completion and learning. The entry point is `system/main.py`, which constructs the runtime (configuration, memory, governor, sandbox, researcher) and hands control to `GoalRunner.run()` in `agentic/loop.py`. The pipeline stages are:

### 3.1 Mode Selection and Goal Intake

The user supplies a goal through one of four interfaces (WebUI, WhatsApp, Slack, or CLI), all mediated by a local `Llama 3.2` front-end chat layer (served via Ollama) that keeps inexpensive conversational turns separate from the costly agentic reasoning model. The runner selects one of three modes:

- **Plan mode (default):** the goal proceeds directly to research and planning.
- **Ask mode:** the `InterviewRunner` (`agentic/interview.py`) conducts a guided interview, producing a `Spec` (`agentic/spec.py`) that is verified before planning proceeds.
- **Execute mode:** an attached spec sheet can supply requirements, or the goal runs straight through.

The `Spec` model (`agentic/spec.py`) captures requirements, budgets, and placeholders; `parse_spec_sheet()` and `Spec.verify()` enforce structure. The interview exchanges are recorded in `interview.py`, and the spec can be persisted via `InterviewRunner._save_spec()`.

### 3.2 Research and Recall

Before planning, the `Researcher` (`agentic/research.py`) gathers facts with sources. Unlike model assertions, research produces `Source` objects (URL, excerpt) attached to claims. The researcher supports web search (Tavily or SearXNG), YouTube search and transcripts (YouTube Data API), and hybrid recall over the agent's own memory: episodic conversation records and a knowledge base, ranked by a dense/sparse hybrid (`_hybrid_search` in `memory/stores.py`). Research results are cached (`agentic/research_cache.py`) and gated by an allowlist (`agentic/research_allow.py`). A `deep_researcher` (`agentic/deep_research.py`) provides a more thorough research mode.

### 3.3 Planning as a DAG

The `PlanningMixin._plan()` method (`agentic/planning.py`) constructs a `Plan` (`agentic/run_types.py`) represented as a `DAG` (`agentic/dag.py`). Each `DAGNode` carries a step description, arguments, a deliverable, dependencies (`depends_on`), and acceptance criteria. The DAG—not a loose list—encodes what depends on what, enabling parallel execution levels (`DAG.compute_levels`) and a definition of "done" per step.

Planning incorporates failure history via `_failure_lessons_note()` and `_research_and_replan()`, which replans when research changes the plan. The planner also handles image-edit goals (`_fallback_image_edit_plan`) and queries memory for plan variants (`_memory_query_variants`).

### 3.4 DAG Adaptation from Experience

Before execution, Aidon may adapt a previously saved workflow. `agentic/adapt.py` generalizes nodes from an past experience (`generalize_nodes`), builds a word map between old and new goals (`_word_map`, `_replace_word`), and re-instantiates the template for the new goal (`instantiate_template`). `dag.py`'s `adapt_dag`, `compose_dags`, and `combine_dags` merge and adapt DAGs. Adaptation is gated by a similarity threshold (`memory.experience.dag_similarity_threshold`), and `_assumption_holds` checks whether an old assumption still holds for the new goal.

### 3.5 Sandbox Execution with Checkpointed Resume

The `DAGExecutor` (`agentic/dag_executor.py`) executes the DAG in an isolated `Sandbox` (`capabilities/sandbox.py`). The sandbox runs commands in a confined workdir with resource limits (CPU seconds, memory, file size, process count) and optional isolation via Bubblewrap or the configured backend. `Sandbox.run()` returns a `SandboxResult` with an `ok()` predicate.

The executor supports parallel execution of independent levels (`execute_parallel`), crash-resume via per-node checkpoints (`_set_checkpoint`/`_get_checkpoint`), and a DAG fingerprint for identity verification. Only failed steps are repaired, up to `MAX_ATTEMPTS` (three) per `run_types.py`. Verification is by code: `verify.py`'s `verify_plan()` and per-criterion checkers (e.g., `budget_currency_criteria`, `requested_exact_content_criteria`) inspect deliverables and the workdir. An optional model second opinion (`verifier_model.py`) is off by default.

### 3.6 Human Approval Gate

Before any live action, the `ApprovalGate` (`interface/approval.py`) presents a decision card to the human. `ApprovalGate.ask()` blocks until a `Decision` (approve/reject) is returned, or the timeout elapses—on timeout the gate fails closed. Approvals can be delivered via reply (`approve`/`reject`) on WhatsApp or Slack. The `preapproval_gate.py` and `preapproval.py` modules support pre-approval configurations. No unverified work proceeds to live execution.

### 3.7 Live Execution and Rollback

Once approved, `plan_execution.py` (`PlanExecutionMixin`) and `dag_executor.py` carry out live actions. Live actions are restricted to an allowlist (`run_types.py`'s `SIDE_EFFECT_TOOL_WORDS` and the runner's `allowed_side_effect_tools`). On failure, the system verifies and rolls back (`dag.py`'s `plan_is_reversible` supports rollback decisions). `run_control.py` provides runtime run control, and `mode_stops.py` defines stopping conditions.

### 3.8 Learning and Capability Acquisition

After a successful run, the DAG and any new skills are persisted. `dag_store.py`'s `DagStore.learn()` saves the workflow for future recall; `dag_store.py`'s `list_dags()` and `get()` support retrieval and adaptation to similar goals (`_goal_slug`, `_goal_words` for matching).

Capability acquisition runs through `capabilities/plugins.py`: `commit_plugin()` performs a preflight scan (`plugin_scan.py` blocks unsafe patterns, enforces size limits, detects secrets), `adoption_gate()` requires human approval, and `PluginRegistry.adopt()` registers the plugin. `skill_lifecycle.py`'s `LifecycleStore` tracks the candidate→validated→trusted lifecycle, and `governor_check()` caps daily learning. Only trusted skills enter plan prompts (`_trusted_skill_stems`). The idle `run_learn_cycle()` (`agentic/learn_cycle.py`) consolidates the skill library over time.

### 3.9 Governance and Budgets

The `Governor` (`agentic/governor.py`) enforces file-based caps on API calls, tokens, and learns per conversation, checking before and recording after each step (`check`/`record`). `budgets.py` and `run_types.py` resolve budget currencies and limits; `metrics.py` and `autonomy_metrics.py` track autonomy metrics. A `trace` (`agentic/trace.py`) records the run for inspection, and `delivery_summary.py`/`result_delivery.py` handle result delivery.

### 3.10 Memory Framework

`memory/memory.py`'s `Memory` class unifies `SQLite` + `FAISS` (preferred) or `Qdrant` stores (`memory/stores.py`) with `EmbeddingGemma 2` embeddings (`memory/embedder.py`, loaded locally via Sentence Transformers/PyTorch). It records conversational turns, episodic events, and knowledge points with dense and sparse vectors; hybrid retrieval (`_hybrid_search`) combines both. `entity_graph.py` maintains an entity graph, `kb.py` the knowledge base, `experience.py` the experience store, and `redaction.py` redacts sensitive content before storage/recall. Retention and pruning (`retention.py`) manage memory lifetime.

## 4. Evaluation

Aidon's capabilities are described below honestly from the codebase snapshot. This section reports *what the code implements*; it does not include benchmark numbers, accuracy figures, or speed measurements, because the snapshot provides none. No quantitative performance claims are made.

**Natural-language and interview-driven goal intake.** The interview flow (`interview.py`, `spec.py`) is implemented: the agent asks questions, records exchanges, and verifies a spec sheet. Goal intake works across WebUI, WhatsApp, Slack, and CLI interfaces (`interface/` modules `webui.py`, `whatsapp.py`, `slack_inbound.py`/`slack_polling.py`, `repl.py`).

**Self-expanding capabilities.** The full plugin/skill acquisition pipeline exists in the snapshot: sandbox testing (`plugin_runtime.py`, `skill_test_backend.py`), security scanning (`plugin_scan.py`, `security_gate.py`, `security_rules/`), human adoption gating (`plugin_acceptance.py`, `plugins.py`'s `commit_plugin`), and the candidate→validated→trusted skill lifecycle (`skill_lifecycle.py`, `skill_library.py`, `skill_import.py`). The capability hub (`capability_hub.py`, `capability_registry.py`, `capability_lookup.py`) discovers and registers tools.

**Human-in-the-loop decision.** The approval gate (`interface/approval.py`) with fail-closed timeout, the decision card, and WhatsApp/Slack reply-based approval (`reply_delivery.py`) are implemented. The sandbox-isolation seam (`sandbox.py`) and code-based verification (`verify.py`) precede live action.

**DAG workflow generation and reuse.** The adaptive DAG (`dag.py`), checkpointed executor (`dag_executor.py`), adaptation logic (`adapt.py`), and file-based DAG store (`dag_store.py`) are present, enabling recall and adaptation of prior workflows.

**Research and recall.** The researcher (`research.py`) with source-attributed facts, hybrid memory recall (`memory/`), and deep research (`deep_research.py`) are implemented.

**Models and integrations.** The agent routes to Muse Spark Open for reasoning (`system/model_client.py`'s `MetaModelAPIClient`, `NativeModelClient`), optional Muse Image 1.0 for image generation (`capabilities/image_gen.py`), Muse Voice Transcribe for speech-to-text (`capabilities/voice.py`), and local Llama 3.2 via Ollama for front-end chat. Supporting services (Clef 9B routing, EmbeddingGemma 2 embeddings, Fish Audio TTS, Modal/Docker sandboxing) are wired in.

Because the codebase was built during a 10-day hackathon and is explicitly marked experimental and under active development, the above capabilities are *present in code*, not *validated against benchmarks*. The README itself states that not all planned agentic capabilities are implemented yet and that the implementation is under development.

## 5. Limitations

Several limitations are grounded in the snapshot:

- **Experimental, incomplete state.** The project is explicitly under active development, built in a 10-day hackathon. Not all planned agentic capabilities are implemented; the roadmap (`docs/ROADMAP.md`) distinguishes what is built from what is not.
- **No quantitative evaluation.** The snapshot contains no benchmark numbers, accuracy figures, or speed measurements. Any such claim is intentionally absent.
- **Procedural 3D game-asset generation is not functional.** Cube, sphere, and cylinder primitives exist, but a game-maker requesting an arbitrary crate, chair, or sword receives no usable mesh yet.
- **No dedicated live toolset subsystem.** Individual live tools exist (YouTube, webcam), but a dedicated live toolset distinct from sandbox tools is not yet implemented.
- **No stronger sandbox backend behind the isolation seam.** Bubblewrap remains the default; a Tier-2 backend is only a spike/idea.
- **No deterministic plan validation.** There is no canonical plan format plus a cross-file validator ensuring plan, ledger, and deliverables agree by code before approval.
- **Model second-opinion verification is off by default**, meaning code verification is the primary (and for many runs, sole) verification mechanism.
- **Security scanning is pattern-based** (`plugin_scan.py` blocks by pattern/size/secret regex), not a formal proof of safety; adoption still requires human approval.
- **No central service, but provider data leaves the local machine** when Modal, Fish Audio, Gmail, or Slack are selected; keys remain in local configuration outside the repository.

## 6. Conclusion

Aidon is an autonomous AI agent that takes a user's goal in natural language and executes it through a transparent, verifiable pipeline: interview or direct intake, source-attributed research, DAG-structured planning, sandboxed execution with code verification, a fail-closed human approval gate, live deployment with rollback, and experience-based learning. Its distinguishing design choices are verifiability over assertion (code-checked deliverables, isolated sandbox, optional model second opinion), human consent at every consequential step, and adaptive workflow reuse via DAG adaptation. Built from scratch during the Meta Global AI Developer Hackathon and grounded in local models and services, Aidon prioritizes safety and owner control alongside autonomy. It remains experimental and under active development, with the roadmap outlining capabilities yet to be implemented.

## References

1. OppaAI/Aidon repository (commit 5ecbbdec, 2026-11-04) — the pinned codebase snapshot, including `README`, `src/` tree layout, and flow-critical file signatures used throughout this paper. Available at: https://github.com/OppaAI/Aidon
2. Aidon `README` — project overview, hackathon capabilities statement, model stack, quickstart, and layout documentation.
3. Aidon `src/` source tree (snapshot) — the full `src/` directory listing used to derive the architecture in Section 3.
4. Aidon `docs/FEATURES.md` — the four hackathon capabilities and Mermaid workflow diagrams.
5. Aidon `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries.
6. Aidon `docs/USAGE.md` — WebUI and messaging, core loop, spec sheet, tools and plugins, research, live execution, budgets, trace, and MCP.
7. Aidon `docs/SECURITY.md` — trust boundaries and safe operation.
8. Aidon `docs/ROADMAP.md` — what is built, what is not built yet, and post-hackathon directions.
9. Aidon `docs/INSTALLATION.md` and `docs/CONFIGURATION.md` — prerequisites, setup, model configuration, and `.env`/home configuration.
10. Aidon `deepwiki.com/OppaAI/Aidon` — community-maintained DeepWiki documentation.