# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution with Self-Grown Capabilities

## Abstract

Aidon is an autonomous AI agent designed to execute user goals expressed in natural language while maintaining human oversight and verifiable correctness throughout the workflow. Built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), Aidon addresses the gap between users who want to accomplish complex tasks with AI and users who lack the prompt-engineering or procedural knowledge to guide an agent step-by-step. The system accepts a goal through chat, WhatsApp, Slack, or the command line, optionally conducts a guided interview to produce a verified specification, and then researches, plans, executes, verifies, and learns from the task. Planning produces a directed acyclic graph (DAG) of steps with explicit deliverables and acceptance criteria rather than a loose task list. Execution occurs first in an isolated sandbox (Modal Sandbox, Docker, Bubblewrap, subprocess, or SSH to a VM), with code-based verification and an optional model-based second opinion. Only failed steps are repaired, up to three attempts. A human approval gate with fail-closed timeout behavior reviews every consequential action before it goes live. After successful completion, the DAG and any newly created tools or skills are persisted so that future similar goals can recall and adapt prior workflows, reducing repeated planning effort. Aidon's model stack centers on Meta's Muse Spark Open reasoning model, supplemented by Llama 3.2 for local chat, Clef 9B for decision routing, EmbeddingGemma 2 for dense retrieval, and optional Muse Image and Muse Voice Transcribe models. The entire system runs on the user's own machine with no central hosted service.

## 1. Introduction

Many users wish to leverage AI for complex, multi-step tasks but lack the expertise to decompose goals into effective prompts or to steer an agent through the necessary procedure. Existing agent frameworks often place the burden of workflow design on the user or execute autonomously without sufficient verification and human consent. Aidon addresses both concerns: it autonomously figures out the workflow to accomplish a user's goal while keeping the human in the decision loop and verifying each step by code rather than by model assertion alone.

The contributions of Aidon, as realized in the hackathon snapshot, are:

- **Natural-language goal intake with optional guided interview.** Users describe goals in plain language. In Ask mode, the agent interviews the user to fill in missing details and produces a verified specification before planning. Plan mode (the default) proceeds directly to planning; an attached spec sheet can also supply requirements, and Execute mode runs straight through.
- **DAG-based planning with deliverables and acceptance criteria.** Plans are represented as directed acyclic graphs where each step declares its deliverable and dependencies, so the agent knows what depends on what and what "done" means for each step.
- **Sandbox-first execution with code-based verification.** Every plan executes in an isolated sandbox before any live action. Verification is performed by code (with an optional, off-by-default model second opinion). Only failed steps are repaired, at most three attempts.
- **Human approval gate with fail-closed behavior.** A decision card presents every consequential action to the human for approval before it goes live. The approval card fails closed on timeout, and approvals can be given by replying `approve` or `reject` on WhatsApp or Slack.
- **Self-grown capabilities through tool and skill creation.** The agent can draft, sandbox-test, and adopt new tools and skills. A tool plugin is a directory with a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Workflow recall and adaptation.** Successful DAGs are persisted and can be recalled and adapted to similar future goals, reducing repeated planning work and token usage over time.

## 2. Related Work

Aidon sits within the broader space of autonomous AI agent systems that aim to execute multi-step goals with minimal human prompting. Prior approaches vary widely in how much workflow structure they impose, how they handle verification, and how much human oversight they require. Some systems rely on the model itself to produce and follow a plan; others require the user to predefine the workflow. Verification also differs: some agents trust model-generated outputs, while others check results against executable criteria. Human-in-the-loop designs range from optional review checkpoints to mandatory approval gates. Aidon combines DAG-structured planning, sandbox-first execution, code-based verification, and a fail-closed approval gate within a single pipeline, while also supporting autonomous capability growth through adoptable tool plugins and skills with a formal lifecycle. The design is intentionally general and does not build on or extend any single prior system described in the public literature; the implementation was written from scratch during the hackathon.

## 3. Method / Architecture

Aidon's goal-execution pipeline proceeds in a defined order from the user's goal to completion. The following subsections describe each step of the flow.

### 3.1 Goal Intake and Mode Selection

The user provides a goal in natural language through one of four interfaces: the WebUI chat, WhatsApp, Slack, or the command line. The system then selects an execution mode:

- **Plan mode (default):** The goal proceeds directly to research and planning.
- **Ask mode:** The agent conducts a guided interview to fill in missing details, producing a verified specification before planning begins.
- **Execute mode:** The goal runs straight through without interview or spec verification.

An attached spec sheet can also supply requirements directly. The mode selection is handled by the `GoalRunner`, which resolves the mode from the conversation context and any `question_ask` configuration.

### 3.2 Interview and Verified Specification (Ask Mode)

In Ask mode, the `InterviewRunner` engages the user in a structured conversation to elicit missing details. The interview produces a `Spec` object, which is a verified goal specification model. The spec includes placeholders and budget constraints, and it is validated via `Spec.verify()` before planning proceeds. The interview exchange is recorded in memory. If a spec sheet is attached, `InterviewRunner.load_attached_spec()` parses it into the same `Spec` structure. The verified spec then guides research, planning, and verification criteria.

### 3.3 Research and Recall

Before planning, the `Researcher` component gathers factual information relevant to the goal. Research draws from:

- **Web search** via Tavily or SearXNG (configurable).
- **YouTube** via the YouTube Data API, including search, metadata, and transcripts.
- **Hybrid recall** over past episodes and knowledge stored in the memory system. Recall uses dense embeddings (Google EmbeddingGemma 2, loaded locally via Sentence Transformers and PyTorch) combined with keyword sparse vectors, ranked by reciprocal rank fusion (RRF). The memory backend is SQLite with optional FAISS for dense vectors, or Qdrant; the selection is automatic (preferring SQLite+FAISS, falling back to Qdrant, then plain SQLite) and can be forced via `AIDON_MEMORY_BACKEND`.

Research returns a `ResearchReport` containing facts paired with their sources, rather than model assertions. The `research_allow` module gates which sources are permitted.

### 3.4 DAG Planning

The `PlanningMixin` (invoked by `GoalRunner._plan()`) constructs a plan as a `DAG` of `DAGNode` objects. Each node declares:

- A **deliverable** (the artifact or outcome the step produces).
- **Dependencies** (`depends_on`) on other nodes.
- **Acceptance criteria** that define when the step is complete.

The DAG is validated (`DAG.validate()`) to ensure acyclicity and structural correctness. The planner can incorporate failure lessons from past runs, memory context, and skill texts from the trusted skill library. If research reveals that the initial plan is insufficient, `_research_and_replan()` replans with the new information. The maximum number of replans is bounded by `MAX_REPLANS`.

### 3.5 DAG Adaptation from Experience

Before planning from scratch, `GoalRunner._composed_plan()` queries past experiences via `dag_similarity_threshold` and attempts to adapt a prior workflow. The `adapt_dag()` function generalizes nodes from the old goal, builds a word map between the old and new goal, and instantiates a template DAG for the new goal. This reduces repeated planning work for similar goals.

### 3.6 Sandbox Execution

The `DAGExecutor` executes the DAG nodes in topological order, respecting dependencies. Execution occurs in a `Sandbox` — an isolated workdir with resource limits (memory, CPU, file size, CPU seconds) and optional network isolation. Supported backends include:

- **Modal Sandbox** (remote, via Modal).
- **Docker** (local or remote).
- **Bubblewrap** (local, default for isolation).
- **Subprocess** (local, for lightweight tasks).
- **SSH to a VM** (for an owner-operated virtual machine).

The `DAGExecutor` supports parallel execution of independent nodes via `execute_parallel()`, with crash-resume checkpoints keyed by node ID. If a node fails, the executor records the failure and the plan-level repair logic (in `PlanRunMixin._execute_plan()`) attempts repair of failed steps, up to `MAX_ATTEMPTS` (three) and `MAX_PLAN_REPAIRS`.

### 3.7 Code-Based Verification

After each step (and before approval), the `verify` module checks deliverables against acceptance criteria using code, not model assertion. Verification functions such as `budget_currency_criteria()`, `requested_shopping_item_criteria()`, and `requested_exact_content_criteria()` inspect deliverable files in the sandbox workdir. The verifier can extract text from PDFs, Office documents, and binary files. An optional model-based second opinion is available via `verifier_model.py` but is off by default. The `plan_guard` and `image_guard` modules enforce safety constraints during planning and execution.

### 3.8 Human Approval Gate

Before any live (non-sandbox) action, the `ApprovalGate` presents a decision card to the human. The card includes the action's kind, title, and body. The human approves or rejects via the WebUI, or by replying `approve` / `reject` on WhatsApp or Slack. The gate is **fail-closed**: if the human does not respond within `timeout_seconds`, the decision defaults to rejection. The `Decision` type records the outcome. The `preapproval_gate` and `preapproval` modules support pre-approval configurations for recurring or trusted workflows.

### 3.9 Live Execution

Once approved, the `PlanExecutionMixin` executes the approved actions in the live environment. Live execution reuses the same sandbox or a live backend, verifies the result, and rolls back on failure. The `plan_is_reversible()` helper determines whether a step's effects can be undone. The `run_finalization` module cleans up and finalizes the run.

### 3.10 Learning and Persistence

After a successful run, the system persists the DAG via `DagStore.save()` and `DagStore.learn()`, so the workflow can be recalled and adapted for future similar goals. New tools and skills are adopted into the `PluginRegistry` and `SkillLibrary`. The `learn_cycle` module runs an idle self-improvement cycle over the skill library, consolidating skills and retiring low-value ones. The `experience` and `failure_lessons` modules record what worked and what did not. The `governor` module enforces file-based caps on calls, tokens, and learns per conversation, failing closed when limits are reached.

### 3.11 Capability Acquisition and Lifecycle

The `capability_hub` and `capability_registry` manage the agent's tool and skill inventory. Tool plugins are directories containing a manifest and module files. The adoption flow is:

1. **Drafting:** `plugin_generation` creates a candidate plugin.
2. **Sandbox testing:** `plugin_runtime` and `skill_test_backend` test the plugin in the sandbox.
3. **Security scanning:** `plugin_scan` checks for unsafe patterns (blocking types, secret leakage, size limits).
4. **Human approval:** `ask_plugin_approval` presents the preflight findings to the human.
5. **Adoption:** `commit_plugin` registers the plugin in the `PluginRegistry`, making it available immediately for the current run and all future goals.

Skills follow a **candidate → validated → trusted** lifecycle managed by `SkillLifecycle`. Only trusted skills enter plan prompts. The `acquisition_governor` and `mcp_acquisition` modules gate how many new capabilities can be adopted.

### 3.12 Model Stack

Aidon's model and inference stack is composed of:

| Role | Model / Service | Provider |
|------|-----------------|----------|
| Main agentic reasoning (goal understanding, interviewing, planning, DAG construction, workflow recall/adaptation, step repair, verification) | Muse Spark Open | Baseten API |
| Front-end chat | Llama 3.2 | Local Ollama |
| Decision routing and ranking (intent routing, workflow selection) | Clef 9B | Modal |
| Embedding (dense retrieval) | EmbeddingGemma 2 | Local (Sentence Transformers + PyTorch) |
| Speech-to-text (optional) | Muse Voice Transcribe | Meta Model API |
| Image generation/editing (optional, approval-gated) | Muse Image 1.0 | Meta Model API |
| Segmentation (video editing) | SAM | Meta Model API Responses API |
| Text-to-speech (output) | Fish Audio | Fish Audio |

The `ModelClient` hierarchy (`HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, `FakeClient`) provides a unified chat interface with streaming and tool-call parsing. The `model_router` and `clef_client` modules route lightweight conversational turns to the local Llama 3.2 model and agentic planning calls to Muse Spark Open, keeping costs down. The `governor` enforces budget caps per conversation.

### 3.13 Memory and Knowledge Base

The `Memory` class (in `memory.py`) provides episodic, semantic, and procedural memory. It records conversation history, episodic runs (with attachments), and knowledge base entries. The `entity_graph` tracks entities and their relationships. `KB` (knowledge base) and `library` store reusable knowledge. `Redaction` ensures sensitive content is stripped before persistence. `Retention` and `prune` manage memory decay and cleanup. `Recall_budget` limits the cost of retrieval.

### 3.14 Interface and Delivery

The `interface` package provides the WebUI (with pages for runs, workflows, settings, studios, and labs), messaging integrations (WhatsApp, Slack inbound/inbox/polling), the v1 API, MCP (Model Context Protocol) client and server, triggers, scheduler, and result/reply delivery. The `repl` module provides a conversational command-line interface. The `run_control` module manages run lifecycle. The `report` and `delivery_summary` modules produce final summaries.

## 4. Evaluation

This section describes what Aidon can do, grounded solely in the provided snapshot. No benchmark numbers, accuracy figures, or speed claims are made, as the snapshot contains no such measurements.

**Capabilities demonstrated in the snapshot:**

- **Natural-language goal execution.** Users can give a goal in plain language via WebUI, WhatsApp, Slack, or CLI, and Aidon plans and executes it.
- **Guided interview for verified spec.** Ask mode conducts a structured interview and produces a verified `Spec` before planning.
- **DAG-based planning.** Plans are directed acyclic graphs with steps, deliverables, dependencies, and acceptance criteria.
- **Sandbox-first execution.** Plans execute in an isolated sandbox (Modal, Docker, Bubblewrap, subprocess, or SSH VM) before any live action.
- **Code-based verification.** Deliverables are checked against acceptance criteria by code, with an optional model second opinion.
- **Human approval gate.** A fail-closed decision card requires human approval before live actions; approvals can be given on WhatsApp or Slack.
- **Rollback on failure.** Live steps that fail verification can be rolled back.
- **Failed-step repair.** Up to three attempts repair failed steps.
- **Tool and skill creation.** The agent can draft, test, scan, and adopt new tool plugins and skills, with a candidate → validated → trusted skill lifecycle.
- **Workflow recall and adaptation.** Past successful DAGs are persisted and can be adapted to new, similar goals.
- **Research with sources.** Web search (Tavily/SearXNG) and YouTube research return facts paired with source excerpts.
- **Memory and RAG.** Hybrid dense + sparse retrieval over episodic and semantic memory, with SQLite+FAISS or Qdrant backends.
- **Voice input and output.** Muse Voice Transcribe enables speech-to-text; Fish Audio provides text-to-speech output.
- **Image generation/editing.** Muse Image 1.0 is available as an approval-gated, credit-aware tool.
- **Social publishing.** One-way publishing to Threads and Instagram; YouTube search, metadata, transcripts, and upload.
- **Budget governance.** File-based caps on calls, tokens, and learns per conversation, failing closed at limits.
- **Local-first, no central service.** The entire system runs on the user's machine; keys remain in local configuration.

**What is not yet demonstrated (per the README's own "Future" section):**

- Procedural 3D game-asset generation (primitives exist but no usable meshes yet).
- A dedicated live toolset subsystem (individual live tools exist, but not as a distinct subsystem).
- A stronger Tier-2 sandbox backend behind the isolation seam (spike only).
- Deterministic plan validation via a canonical plan format and cross-file validator.
- A biological simulation layer with fruit fly connectome.

## 5. Limitations

The following limitations are grounded in the snapshot and the project's own documentation:

- **Experimental status.** The README marks Aidon as "experimental" and states it was built during a 10-day hackathon. Not all planned agentic capabilities are implemented yet.
- **No benchmark numbers.** The snapshot provides no accuracy, speed, or throughput measurements. Whether Aidon outperforms other systems on any metric is not established by the provided materials.
- **Limited 3D asset generation.** Procedural game-asset generation is not yet functional; only primitive shapes (cube, sphere, cylinder) exist.
- **No dedicated live toolset.** Individual live tools (e.g., YouTube, webcam) exist, but a dedicated live toolset subsystem distinct from sandbox tools is not yet built.
- **Sandbox backend is default-tier.** Bubblewrap is the default isolation backend; a Tier-2 backend behind the isolation seam is only a planned spike.
- **Deterministic plan validation is not built.** There is no canonical plan format or cross-file validator that enforces plan, ledger, and deliverable agreement by code before approval.
- **Model verifier is off by default.** The optional model-based second opinion for verification is disabled by default, meaning verification relies primarily on code-based criteria.
- **Image generation is approval-gated and credit-aware.** Image generation requires explicit approval and consumes credits, limiting its use in unattended workflows.
- **No central orchestration.** Because Aidon runs locally with no hosted service, remote coordination across multiple machines is not provided out of the box.
- **Capability acquisition is human-gated.** New tools and skills require human approval before adoption, which limits fully autonomous capability growth.
- **Research depends on external APIs.** Web search (Tavily/SearXNG) and YouTube research require API credentials and network access; they are not available in fully air-gapped setups.

## 6. Conclusion

Aidon is an autonomous AI agent that executes user goals expressed in natural language while maintaining human oversight, code-based verification, and sandbox-first safety. Its pipeline — goal intake, optional interview, research, DAG planning, sandbox execution