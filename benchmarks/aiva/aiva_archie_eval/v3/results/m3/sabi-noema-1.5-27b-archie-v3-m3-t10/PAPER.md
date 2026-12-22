# Aidon: A Verifiable Autonomous Agent for Natural-Language Goal Execution

## Abstract

Aidon is an autonomous AI agent that accepts a single goal expressed in plain natural language and carries it through research, planning, sandboxed execution, human approval, live action, and learning. Built during a ten-day hackathon (October 26 – November 4, 2026), Aidon is designed around four principles: (1) natural-language and interview-based goal intake so users without programming experience can direct the agent; (2) self-growing capabilities through a gated tool-and-skill acquisition pipeline; (3) a mandatory human approval gate before any live (side-effecting) action, with fail-closed timeout semantics; and (4) directed-acylic-graph (DAG) workflow representation that records dependencies, deliverables, and acceptance criteria for each step, enabling recall and adaptation of previously successful workflows. The core loop is implemented as a `GoalRunner` that composes planning, research, DAG construction, sandbox execution (Modal, Docker, Bubblewrap, or SSH-VM backends), code-based verification with bounded repair (at most three attempts), an `ApprovalGate`, and a learning cycle that persists DAGs and skills. Memory is backed by SQLite with optional FAISS dense indexes or Qdrant, using EmbeddingGemma 2 for vector encoding. All code in the repository was written from scratch; the project is explicitly experimental and not all planned capabilities are implemented.

## 1. Introduction

A growing number of users want to accomplish complex, multi-step tasks with AI assistance but lack the fluency to write effective prompts or manually decompose a goal into tool calls. Existing agent frameworks often require the operator to specify intermediate steps, select tools explicitly, or accept opaque model outputs without verifiable intermediate artifacts. Aidon addresses this gap by accepting a single natural-language goal—delivered via command line, WebUI, WhatsApp, or Slack—and autonomously researching, planning, building the necessary tooling if absent, executing in an isolated sandbox, and presenting a single approval card before any live action proceeds.

Aidon's contribution is not a new model or a new benchmark, but an engineering architecture that makes autonomous execution *verifiable* and *consent-bounded*. Concretely, the system (i) structures plans as DAGs with per-node deliverables and acceptance criteria rather than unordered step lists; (ii) verifies deliverables by code (reading files, checking ledgers, extracting PDF or Office text) rather than by model assertion; (iii) gates every live-action boundary behind a human `ApprovalGate` that fails closed on timeout and can be answered from messaging channels; (iv) acquires new tools and skills only after sandbox testing, static scanning for unsafe patterns, and explicit human approval; and (v) persists successful DAGs to a file-based store so that similar future goals can recall and adapt prior workflows instead of replanning from scratch.

The project was written entirely during the Meta Global AI Developer Hackathon. It is experimental, explicitly documented as under active development, and some planned agentic capabilities are not yet implemented.

## 2. Related Work

Aidon belongs to the broader family of autonomous language-model agents that couple a large language model to tools and an execution environment. General agent loops (plan → act → observe → repeat) have been explored in a variety of research and open-source settings. Aidon shares the high-level loop structure but distinguishes itself in several ways observable in the snapshot.

First, the plan is not a flat list but a DAG with explicit `depends_on` edges, per-node deliverables, and acceptance criteria. The `DAG` class in `src/agentic/dag.py` provides `topological_order`, `validate`, and `compute_levels` methods, and the `DAGExecutor` in `src/agentic/dag_executor.py` supports parallel execution of independent nodes with crash-resume checkpoints.

Second, verification is code-based and evidence-driven. The `verify_plan` function in `src/agentic/verify.py` reads actual deliverable files (PDFs, Office documents, ledgers) and checks budget, currency, shopping-item, and exact-content criteria against the file contents, rather than asking the model whether the task "looks done."

Third, capability acquisition is governed. The plugin pipeline in `src/capabilities/plugins.py` requires sandbox testing, an AST-based scan (`plugin_scan.py`), a blocking-types check, and a human approval gate before a plugin's tools become callable. Skills follow a candidate → validated → trusted lifecycle tracked in `src/capabilities/skill_lifecycle.py`, and only trusted skills enter planning prompts.

Fourth, the approval model is fail-closed. The `ApprovalGate` in `src/interface/approval.py` blocks on a thread with a timeout; if the human does not respond, the decision is a rejection, not an implicit acceptance. Approvals can also be delivered by replying "approve" or "reject" on WhatsApp or Slack.

We do not compare Aidon quantitatively against any other system in this paper, as no benchmark results are present in the snapshot.

## 3. Method and Architecture

This section describes the goal-execution pipeline in the order it executes, from the user's goal to completion. All references are to components present in the pinned snapshot.

### 3.1 Entry and Configuration

The entry point is `src/system/main.py`, which parses CLI arguments (including a `goal` subcommand), loads configuration via `src/system/config.py` (environment variables and a `.env` file under `$AIDON_HOME`), and dispatches to either the WebUI (`cli_webui.py`), the conversational REPL, or a direct goal run. `src/system/runtime.py` provides shared construction helpers: `_run_sandbox`, `_run_workspace`, `_make_governor`, `_make_memory`, and `_make_web_researcher`. The user can launch the system with `./launch.sh` (WebUI at port 8765), `./launch.sh --cli` (command-line chat), or `./launch.sh goal "..."` (single-goal execution).

### 3.2 Goal Intake and Mode Selection

The user supplies a goal in natural language. Three modes are available:

- **Plan mode (default):** The agent proceeds directly to research, planning, and execution.
- **Ask mode:** A guided interview (`src/agentic/interview.py`, `InterviewRunner`) asks the user clarifying questions in chat to fill in missing details. The interview produces a verified `Spec` (defined in `src/agentic/spec.py`) with structured fields, a budget, and acceptance criteria. An attached spec sheet can also supply the requirements.
- **Execute mode:** The agent runs straight through without the interview phase.

The `InterviewRunner` tracks exchanges, prefills from prior context, and saves the resulting spec. The `Spec.verify()` method confirms the specification is complete before planning begins.

### 3.3 Research and Recall

Before planning, the agent performs a research phase. `src/agentic/research.py` defines a `Researcher` that fetches URLs (with an optional allowlist and redirect blocking via `_NoRedirect`) and produces a `ResearchReport` containing `Source` entries with facts tied to source excerpts. The system also integrates web search (Tavily or SearXNG) and YouTube search/transcript retrieval (`src/social/youtube.py`, `src/social/youtube_transcript.py`).

In parallel, the planning mixin (`src/agentic/planning.py`) queries memory for relevant prior episodes and knowledge. `src/memory/memory.py` provides `recall` and `recall_both` methods that search episodic and knowledge collections using the configured store. The embedder (`src/memory/embedder.py`) uses Google EmbeddingGemma 2, loaded locally via Sentence Transformers and PyTorch, to produce dense vectors. The store layer (`src/memory/stores.py`) supports SQLite, SQLite+FAISS, or Qdrant backends, with hybrid dense+sparse retrieval and reciprocal-rank-fusion (`_rrf`) ranking.

### 3.4 Planning and DAG Construction

The `PlanningMixin` (`src/agentic/planning.py`) calls the model to construct a plan given the goal, any failure context from prior attempts, the spec, research context, and available skill text. Plans are represented as DAGs (`src/agentic/dag.py`). Each `DAGNode` carries an id, name, arguments, a deliverable description, a list of `depends_on` node ids, and acceptance criteria. The `DAG` class provides `add`, `remove`, `modify`, `reorder`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, and `compute_levels`.

If the goal matches a previously saved workflow, the adaptation module (`src/agentic/adapt.py`) recalls the stored DAG and adapts it to the new goal using word-level mapping (`_word_map`, `_replace_word`, `_replace_in_args`), node generalization, and template instantiation, rather than replaying the old plan verbatim. The `dag_from_experience` and `adapt_dag` functions in `dag.py` perform this adaptation with model assistance. Multiple DAGs can be composed (`compose_dags`, `combine_dags`).

### 3.5 Sandbox Execution

Execution occurs in an isolated environment. `src/capabilities/sandbox.py` defines the `Sandbox` class, which runs commands in a confined workdir with configurable resource limits (memory, CPU time, file size, process count) and a backend selector (Bubblewrap by default, Docker, Modal remote sandbox, or SSH to a user-operated VM). Network access is gated by an `allow_network` flag. The `SandboxResult` records success/failure.

The concrete tools the loop can call are registered in `src/capabilities/tools.py` (`ToolRegistry`), which confines file operations to the workdir and provides a calculation tool. Additional capabilities live under `src/capabilities/`: image generation (`image_gen.py`), video processing (`video.py`), document generation (`docgen.py`, `documents.py`), email (`email.py`, `gmail.py`), GitHub interaction (`github_tools.py`), Playwright browser automation (`playwright_mcp.py`), SAM segmentation (`sam.py`), charts (`charts.py`), Unity 3D primitives (`unity.py`), and more.

The `DAGExecutor` (`src/agentic/dag_executor.py`) iterates over nodes in topological order (or in parallel via `execute_parallel`), calling the appropriate executor for each node. It maintains per-node checkpoints (keyed by node id and DAG fingerprint) so that a crashed run can resume from the last completed node rather than restarting.

### 3.6 Verification

After sandbox execution, the plan is verified by code, not by model assertion. `src/agentic/verify.py` provides `verify_plan`, which checks each acceptance criterion against the actual deliverable files in the workdir. Specific checkers include `budget_currency_criteria` (reads ledger files, sums currency amounts), `requested_shopping_item_criteria`, and `requested_exact_content_criteria`. The module can extract text from PDFs (`_extract_pdf_text`), Office documents (`_extract_office_text`), and binary files (`_extract_binary_text`), and reads the first N characters of any deliverable (`read_deliverable`).

An optional model-based second opinion (`src/agentic/verifier_model.py`) is available but off by default.

### 3.7 Repair

If verification fails, the failed steps are repaired. The repair loop is bounded: `MAX_ATTEMPTS` (defined in `src/agentic/run_types.py`) limits the total number of execution attempts, and `MAX_PLAN_REPAIRS` limits the number of replanning iterations. Only the failed steps are re-executed; steps that passed verification are not repeated. The repair logic is coordinated by `PlanRunMixin` (`src/agentic/plan_run.py`) and `src/agentic/repair.py`.

### 3.8 Human Approval

Before any live (side-effecting) action leaves the sandbox, the system presents an approval card. `src/interface/approval.py` defines `ApprovalGate` with an `ask` method that blocks on a thread for a configurable timeout. The gate is fail-closed: if the timeout expires without a human decision, the result is a rejection (`Decision`). The approval can be given interactively in the CLI/WebUI, or by replying "approve"/"reject" on WhatsApp (`src/interface/whatsapp.py`) or Slack (`src/interface/slack_inbound.py`, `src/interface/slack_inbox.py`). The gate is wired into the `GoalRunner` constructor and consulted at the sandbox-to-live boundary.

### 3.9 Live Execution and Rollback

Only after approval does the agent execute the approved actions outside the sandbox. Live execution is handled by `src/capabilities/live.py` and `src/capabilities/execution.py`. On failure, a rollback is attempted to restore the pre-action state. The set of tools that are permitted to have side effects is gated by `allowed_side_effect_tools` (passed to `GoalRunner`) and checked against `SIDE_EFFECT_TOOL_WORDS` in `run_types.py`.

### 3.10 Learning and DAG Persistence

After a successful run, the system persists the DAG to a file-based store (`src/agentic/dag_store.py`, `DagStore`), which saves nodes, the goal text, and layout metadata under the home directory. The `learn` method records the DAG for future recall. New skills acquired during the run are registered in the `PluginRegistry` (`src/capabilities/plugins.py`) and tracked in the `LifecycleStore` (`src/capabilities/skill_lifecycle.py`) through the candidate → validated → trusted lifecycle.

An idle self-improvement cycle (`src/agentic/learn_cycle.py`, `run_learn_cycle`) periodically consolidates the skill library, retiring low-value skills and promoting well-performing ones, subject to a governor cap (`governor_check`).

Budget and rate limits are enforced by the `Governor` (`src/agentic/governor.py`), which tracks per-conversation call counts, token usage, and learn operations against file-based caps, failing closed if limits are exceeded.

### 3.11 Memory Architecture

Memory is managed by `src/memory/memory.py` (`Memory` class), which records points across collections (short-term, episodic, knowledge) via the store layer. The embedder produces dense vectors; the store performs hybrid retrieval combining dense cosine similarity with sparse keyword matching, ranked by reciprocal rank fusion. Retention policies (`src/memory/retention.py`) apply decay scoring and grace-period protection to prune stale entries. Entity relationships are tracked in `src/memory/entity_graph.py`. Redaction (`src/memory/redaction.py`) strips sensitive data before storage.

### 3.12 Model and Inference Stack

The reasoning engine is Muse Spark Open, served via the Baseten API, accessed through `MetaModelAPIClient` or `HttpModelClient` in `src/system/model_client.py`. The model client provides a unified `chat`/`chat_response`/`chat_stream` interface with tool-call parsing (both native and OpenAI-style). Lightweight conversational turns can be routed to Llama 3.2 served locally via Ollama (`NativeModelClient`). Compact routing and ranking decisions (intent classification, workflow selection) use Clef 9B served on Modal (`src/agentic/clef_client.py`, `clef_router.py`, `clef_validate.py`). Image generation uses Muse Image 1.0 through the same Baseten endpoint. Speech-to-text uses Muse Voice Transcribe. Text-to-speech uses Fish Audio. Embeddings use EmbeddingGemma 2. SAM provides segmentation for video-editing workflows.

### 3.13 Plugin and Skill Acquisition

New capabilities are added through the plugin pipeline in `src/capabilities/plugins.py`. A plugin is a directory containing a manifest and module files. Before adoption, the pipeline: (1) runs the plugin in the sandbox (`sandbox_module_paths`), (2) performs a static AST scan (`plugin_scan.py`) checking for blocking types, secrets, and unsafe patterns, (3) enforces size and naming constraints (`MAX_PLUGIN_BYTES`, `NAME_RE`), and (4) requires explicit human approval via the `ApprovalGate`. Only after all checks pass and the human approves is the plugin committed to the `PluginRegistry`, making its tools immediately available in the current run and all subsequent runs. Skills follow the same governance: only skills in the "trusted" state enter planning prompts.

### 3.14 Interface Surfaces

The user can interact with Aidon through: a local WebUI (`src/interface/webui.py` and associated page modules), a command-line REPL (`src/interface/repl.py`), WhatsApp (`src/interface/whatsapp.py`), Slack (`src/interface/slack_inbound.py`), a v1 HTTP API (`src/interface/v1.py`), and an MCP server/client (`src/interface/mcp_server.py`, `src/interface/mcp_client.py`). A scheduler (`src/interface/scheduler_loop.py`) and trigger system (`src/interface/triggers.py`) support automated runs. Run control (`src/interface/run_control.py`) allows stopping or pausing active runs.

## 4. Evaluation

The snapshot does not contain benchmark results, accuracy figures, latency measurements, or comparative evaluations against other systems. The project is explicitly labeled "experimental" and the README states that "not all planned agentic capabilities are implemented yet." The following is an honest description of what the snapshot demonstrates is present:

- **Goal-to-completion pipeline:** The `GoalRunner.run` method (`src/agentic/loop.py`) orchestrates the full sequence—mode selection, research, planning, sandbox execution, verification, repair (bounded), approval, live execution, rollback, and learning. All stages are present as implemented methods or mixins.

- **DAG representation and execution:** The `DAG` and `DAGExecutor` classes implement topological ordering, parallel execution of independent nodes, and crash-resume via per-node checkpoints. The `DagStore` persists DAGs to disk for recall.

- **Code-based verification:** `verify_plan` and its helper criteria checkers read actual file contents (PDFs, Office documents, ledgers) and validate numeric and content criteria. This is present in `src/agentic/verify.py`.

- **Sandbox isolation:** The `Sandbox` class supports Bubblewrap, Docker, and Modal backends with resource limits and network gating. This is present in `src/capabilities/sandbox.py`.

- **Human approval gate:** The `ApprovalGate` is fail-closed and integrated into the goal loop. Approval via messaging channels (WhatsApp, Slack) is implemented.

- **Plugin and skill governance:** The scan, sandbox-test, and approval pipeline for new plugins is present. The skill lifecycle (candidate → validated → trusted) is tracked.

- **Memory and recall:** SQLite, SQLite+FAISS, and Qdrant stores are implemented with hybrid retrieval. EmbeddingGemma 2 is integrated. Episodic and knowledge collections are supported.

- **Multiple interaction surfaces:** WebUI, CLI, WhatsApp, Slack, v1 API, and MCP are present in the source tree.

No quantitative performance data, success-rate figures, or user-study results are included in the snapshot. The README references a demo video (YouTube link present but marked "coming soon") and a standalone intro deck, but no measurement data accompanies them.

## 5. Limitations

The limitations below are grounded directly in the snapshot's own documentation and code structure.

- **Incomplete implementation:** The README explicitly states that "the implementation is still under development, with components continue to be tested as more features are added and deployed," and that "not all planned agentic capabilities are implemented yet."

- **No dedicated live toolset:** The roadmap notes that individual live tools exist (YouTube, webcam) but "a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet" exist.

- **No deterministic plan validation:** The roadmap lists "a canonical plan format plus a cross-file validator, so plan, ledger, and deliverables must agree by code before approval" as not yet built.

- **Weak 3D asset generation:** Only cube, sphere, and cylinder primitives exist in the Unity module; "a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet."

- **No Tier-2 sandbox backend:** A stronger isolation backend behind the isolation seam is listed as a future spike; Bubblewrap remains the default.

- **No central hosted service:** Aidon has no server-hosted component; the user must run the application and WebUI on their own machine or server. Modal, Fish Audio, Gmail, Slack, and other integrations send data to their respective providers when used.

- **Bounded repair and attempts:** The repair loop is capped at `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`. If a step fails all allowed attempts, the run does not proceed further on that branch.

- **Model dependency:** The reasoning quality is bounded by the underlying models (Muse Spark Open, Clef 9B, Llama 3.2). The snapshot does not include ablations isolating model contribution from architecture contribution.

- **No quantitative evaluation:** As noted in Section 4, no benchmarks, accuracy figures, or comparative results are present in the snapshot.

## 6. Conclusion

Aidon is an experimental autonomous agent architecture that couples natural-language goal intake, DAG-structured planning, sandboxed execution, code-based verification, a fail-closed human approval gate, and persistent learning into a single goal-to-completion pipeline. Its distinguishing design choices—DAGs with per-node acceptance criteria, evidence-based verification of file deliverables, governed capability acquisition, and a mandatory consent boundary before live action—address the gap between expressive user goals and verifiable, consent-bounded execution. The entire codebase was written from scratch in ten days, is explicitly incomplete, and invites further development across the roadmap items listed in the repository.

## 7. References

1. Aidon README (pinned snapshot, commit 5ecbbdec, 2026-11-04). Project description, model stack, layout, quickstart, and roadmap. Available in the OppaAI/Aidon repository on GitHub.

2. Aidon source tree listing (pinned snapshot). Directory structure of `src/` with all 24 flow-critical files and their group directories (`agentic`, `capabilities`, `interface`, `memory`, `social`, `system`).

3. Aidon core structure — signatures (pinned snapshot). Function and class signatures (no bodies) for the 24 flow-critical files, including `loop.py`, `interview.py`, `spec.py`, `research.py`, `planning.py`, `dag.py`, `adapt.py`, `dag_executor.py`, `plan_run.py`, `verify.py`, `dag_store.py`, `learn_cycle.py`, `governor.py`, `memory.py`, `stores.py`, `sandbox.py`, `tools.py`, `plugins.py`, `skill_lifecycle.py`, `approval.py`, `main.py`, `model_client.py`, `config.py`, and `runtime.py`.

4. OppaAI/Aidon repository. https://github.com/OppaAI/Aidon. Apache 2.0 license. Status: experimental. Start date: October 26, 2026.

5. Aidon documentation set (referenced in README): `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`. These documents describe the four hackathon capabilities, workflow diagrams, installation, configuration, usage, security boundaries, architecture, and roadmap respectively.