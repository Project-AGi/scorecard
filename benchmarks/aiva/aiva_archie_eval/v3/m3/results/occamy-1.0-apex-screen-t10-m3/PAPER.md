# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution with Adaptive Workflows

## Abstract

Aidon is an autonomous AI agent designed to execute user goals stated in natural language while keeping safety, verification, and human oversight at its core. Built during the Meta Global AI Developer Hackathon, Aidon accepts a goal through chat, WhatsApp, Slack, or the command line, optionally conducts a guided interview to produce a verified specification, and then plans, executes, and learns from the task. Its planning representation is a directed acyclic graph (DAG) of steps with explicit dependencies, deliverables, and acceptance criteria. Execution occurs first in an isolated sandbox (via Modal, Docker, subprocess, or SSH), with correctness checked by code-based verification rather than model assertion alone; only failed steps are repaired, up to three attempts. Before any live action, a decision card presents the plan to the user, failing closed on timeout. After approval and live execution with rollback on failure, Aidon persists successful workflows and newly created tools and skills so that future similar goals can reuse and adapt them. The system combines Meta's Muse Spark Open reasoning model with local Llama 3.2 for conversational front-end, a Clef 9B decision router, and a hybrid memory backend of SQLite, FAISS, and Qdrant backed by EmbeddingGemma 2. This paper describes Aidon's architecture and goal-execution pipeline as captured in the repository snapshot, its capability-acquisition workflow, and its safety design, grounded entirely in the provided codebase documentation.

## 1. Introduction

Many users want to harness AI for complex, multi-step tasks but lack the expertise to write effective prompts, decompose a goal, or guide an agent through the necessary steps. Even capable autonomous agents often prioritize speed and autonomy over verifiability and human consent, which limits their suitability for tasks where correctness and accountability matter.

Aidon addresses this gap with a single, simple interface: the user provides a goal in plain language, and the agent figures out the workflow to accomplish it while using as little time and tokens as possible. The system contributes three integrated capabilities:

1. **Goal intake and specification.** Aidon understands natural-language goals and can interview the user to fill in missing details before planning, producing a verified spec. It supports attached specification sheets, and defaults to a Plan mode with Ask and Execute modes available.
2. **Adaptive DAG planning with sandbox-first execution.** Plans are structured as directed acyclic graphs with deliverables and acceptance criteria. Execution runs in an isolated sandbox first, is verified by code, repairs only failed steps, and gates all live actions through human approval.
3. **Capability growth and workflow memory.** Aidon can draft, test, and adopt new tools and skills, subject to security scanning and human approval. Successful workflows are persisted as reusable, adaptable DAGs so that repeated planning work decreases over time.

Aidon runs entirely locally or on the user's own infrastructure, with no central hosted service, keeping data under user control while leveraging configurable external models and sandboxes.

## 2. Related Work

Aidon sits within the broader space of autonomous AI agent systems. Many recent agents focus on agentic reasoning, tool use, or long-horizon task completion, often relying on large language models to both plan and self-validate. Independence verification, human-in-the-loop approval, and sandboxed execution are common safety concerns, but implementations that tightly couple DAG-based planning, code-first verification, and incremental capability adoption remain less common.

Aidon differs in emphasis rather than in individual components: it combines adaptive DAG planning, sandbox-first execution, code-based verification, and structured human approval into one pipeline, and it treats tools and skills as adoptable artifacts with a lifecycle rather than as fixed function libraries. Relationship to experience-based reuse is also distinctive: previously successful workflows are recalled and adapted by goal shape rather than replayed verbatim.

This paper deliberately avoids citing specific external papers or systems, focusing instead on describing Aidon as it exists in the repository.

## 3. Method / Architecture

Aidon's goal-execution pipeline proceeds in ordered phases from the user's goal to completion. This section describes every phase present in the snapshot.

### 3.1 Mode Selection and Goal Intake

The user supplies a goal through one of four interfaces: the WebUI (`http://127.0.0.1:8765/`), a conversational command-line chat, WhatsApp, or Slack. Aidon then selects a mode:

- **Plan mode (default).** The agent researches and plans autonomously before execution.
- **Ask mode.** A guided interview, conducted in chat rather than decision cards, fills in missing details and produces a verified specification before planning. An attached spec sheet can also satisfy the requirements.
- **Execute mode.** The goal runs straight through with minimal planning overhead.

The entry point is `src/system/main.py` and the goal loop is implemented in `src/agentic/loop.py` via `GoalRunner`. The `InterviewRunner` in `src/agentic/interview.py` handles the Ask-mode conversation, while `src/agentic/spec.py` defines the `Spec` model and manages specification parsing from text or attached sheets, including budget fields.

### 3.2 Research and Recall

Before planning, Aidon conducts research to ground its plan in facts rather than model assertions. The `Researcher` in `src/agentic/research.py` fetches web sources and, per the README, can search the web and YouTube. Research returns a `ResearchReport` containing `Source` objects with excerpts, so that only facts supported by a source excerpt are carried forward.

Simultaneously, Aidon performs hybrid recall over past episodes and knowledge. The memory framework in `src/memory/memory.py` combines a dense vector store with sparse retrieval and citation of past experience. The embedding layer uses EmbeddingGemma 2 (`google/embeddinggemma-2`) through Sentence Transformers and PyTorch. Storage selection prefers SQLite plus FAISS CPU indexes and falls back to Qdrant or plain SQLite; the backend is configurable via `AIDON_MEMORY_BACKEND`. This recall phase supports both planning (by surface) and the later learn phase (for experience reuse), and chunks are routed through the Clef router for ranking and workflow selection.

### 3.3 DAG Planning

Aidon represents plans as directed acyclic graphs rather than loose step lists. `src/agentic/dag.py` defines `DAG` and `DAGNode`, where each node carries its task, deliverable, dependency list, and acceptance criteria. Graph methods include `add`, `remove`, `modify`, `reorder`, `relativize`, and `validate`, ensuring structural integrity.

The `PlanningMixin` in `src/agentic/planning.py` constructs the plan from the goal, specification, research context, and knowledge of prior failure lessons. Planned steps are converted to the execution representation via `to_plan_steps`. After a run completes, the `DagStore` in `src/agentic/dag_store.py` persists the DAG as a learned workflow keyed by goal slug, supporting the WebUI DAG editor and future recall.

### 3.4 Workflow Adaptation

Rather than replaying a retrieved workflow verbatim, Aidon adapts it to the new goal. `src/agentic/adapt.py` generalizes nodes of the prior experience relative to the old goal, builds a word mapping between the old and new goal, and instantiates the template with the new goal. Only assumptions that still hold are preserved; `dag_similarity_threshold` controls whether an experience is recalled at all. This adaptation applies to both tools and skills extracted from the prior workflow.

### 3.5 Capability Acquisition: Tools and Skills

A higher-level capability of Aidon is growing its own capabilities. The plugin system in `src/capabilities/plugins.py` treats tools and skills as adoptable artifacts:

1. **Drafting.** New capability code is created either by the agent or by the user.
2. **Sandbox testing.** The candidate is tested in the sandbox first via `src/capabilities/skill_test_backend.py`.
3. **Security scanning.** `src/capabilities/plugin_scan.py` scans the plugin for blocking patterns (`BLOCKING_TYPES`, `SECRET_RE`) and size limits (`MAX_PLUGIN_BYTES`).
4. **Human approval.** `src/capabilities/plugins.py` promotes the plugin only on human approval through the approval gate.
5. **Adoption.** The tool becomes usable immediately in the current run and in all subsequent goals.

Skills follow a three-stage lifecycle in `src/capabilities/skill_lifecycle.py`: **candidate → validated → trusted**. Only trusted skills enter plan prompts. The `LifecycleStore` records success, failure, and learning, while a governor caps learn attempts per day. The `acquisition_governor` and `plugin_generation`/`mcp_acquisition` modules coordinate this pipeline, with `cross_validate.py` supporting validation.

### 3.6 Sandbox Execution and Code-Based Verification

Execution occurs in an isolated sandbox defined in `src/capabilities/sandbox.py`, which supports Modal Sandbox, Docker, subprocess, and VM execution over SSH. `Sandbox.run` applies resource limits (memory, CPU seconds, file size, process count) and requires isolation when configured.

The `DAGExecutor` in `src/agentic/dag_executor.py` runs the DAG with crash-resume checkpoints keyed per node, supports parallel execution with configurable workers, and maintains partial results. The `PlanRunMixin` in `src/agentic/plan_run.py` coordinates plan-wide validation and repair.

Verification is code-based, not model-based. `src/agentic/verify.py` checks deliverables against acceptance criteria by inspecting the workdir: it extracts text from PDFs and Office documents, checks ledger totals, validates currency criteria, and confirms exact content requirements. A model second opinion, provided by `src/agentic/verifier_model.py`, is off by default and gated behind `_model_verifier_wanted`. Failed steps are repaired with at most three attempts (enforced via `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` in `src/agentic/run_types.py`). Transient errors are distinguished from permanent failures so that check points are preserved and retried rather than recomputed from scratch.

### 3.7 Human Approval Gate

Before any live action, Aidon presents a single decision card. `src/interface/approval.py` defines `ApprovalGate`, which asks the user for a decision (`approve` or `reject`) and fails closed on timeout. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. The `Decision` type records the outcome, and `src/interface/preapproval_gate.py` and `preapproval.py` support pre-approved workflows where appropriate. No unproven work is executed live; sandbox work is verified by code first.

### 3.8 Live Execution and Rollback

Once approved, the plan runs in the live environment. `src/agentic/plan_execution.py` and `src/agentic/plan_guard.py` govern the live phase, distinguishing reversible and irreversible steps based on `SIDE_EFFECT_TOOL_WORDS` in `run_types.py`. Live actions are verified after execution, and on failure, Aidon rolls back. The `tool_dispatch.py` module includes `_critic_wanted` logic to decide whether a critic is active during execution.

### 3.9 Learning and Memory Persistence

After completion, `src/agentic/run_finalization.py` finalizes the run, and `src/agentic/learn_cycle.py` runs the idle self-improvement cycle over the skill library, consolidating skills, retiring weak candidates, and writing survivor notes. The `DagStore.learn` method persists the new DAG; `memory.experience` and `memory.scoring` handle experience recall and retention. Metrics and trace data are recorded via `src/agentic/metrics.py` and `src/agentic/trace.py`, and `src/agentic/budgets.py` tracks usage caps.

The goal loop (`GoalRunner.run`) orchestrates the entire flow: intake, research, planning, adaptation, sandbox execution, verification, approval, live execution, and learning, with each phase passing structured results to the next.

## 4. Models and Supporting Infrastructure

Aidon uses a mixture of Meta models and supporting third-party services. The primary agentic model is **Muse Spark Open**, served through the Baseten API, responsible for goal understanding, interviewing, planning and DAG construction, recall and adaptation of past workflows, repair of failed steps, and verification. The `MetaModelAPIClient` in `src/system/model_client.py` handles inference for these tasks.

Supplementary models and services include:

- **Llama 3.2**, served locally via Ollama, handles the front-end chat experience, keeping the more expensive Muse Spark calls focused on agentic work.
- **Clef 9B**, served on Modal, handles compact routing and ranking decisions, including intent routing and workflow selection.
- **EmbeddingGemma 2**, loaded locally through Sentence Transformers, converts text and images into dense embedding vectors for memory and recall.
- **Muse Voice Transcribe**, provides speech-to-text so users can speak their goals.
- **Muse Image 1.0**, available optionally to generate or edit images and diagrams when a workflow requires them; generation is approval-gated and credit-aware.
- **SAM**, via the Meta Model API Responses API, provides segmentation for video editing tasks.
- **Fish Audio**, providing text-to-speech for voice output.

Execution backends include Model Sandboxes and Docker for remote or containerized isolation, with Bubblewrap and SSH-supported VM execution as alternatives. The `Sandbox` class applies resource limits and enforces isolation boundaries.

Memory relies on SQLite for points and metadata, with option of FAISS CPU indexes for dense vectors or Qdrant as an external store. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is not enabled. The system is designed to preserve an existing configured Qdrant store, preferring SQLite+FAISS otherwise and falling back to Qdrant, then plain SQLite.

## 5. Evaluation

This section describes what Aidon can do based solely on the snapshot. The repository README and guide documents claim four showcase capabilities, and the source tree corroborates substantial implementation depth for each. No benchmark scores, accuracy figures, or throughput measurements are reported in the snapshot, so none are stated here.

**Natural-language goal execution.** The `GoalRunner`, `InterviewRunner`, and `Spec` infrastructure demonstrate a working pipeline from plain-language goal through mode selection, optional interview, planning, execution, and learning. The WebUI, messaging interfaces (`whatsapp.py`, `slack_inbound.py`, `webchat.py`), and command-line entry point confirm deployment on desktop and messaging surfaces. Three.js and three-vrm support an optional 3D avatar viewer, and FFmpeg and Pillow support image and video processing.

**Capability growth.** The tool/plugin system with manifest-and-module structure is implemented across `plugins.py`, `plugin_scan.py`, `plugin_acceptance.py`, `plugin_generation.py`, and `plugin_runtime.py`, with a committed architectural lifecycle (`skill_lifecycle.py`) and a skill library (`skill_library.py`). The capability registry and hub (`capability_registry.py`, `capability_hub.py`, `capability_lookup.py`) and tool catalog (`tool_catalog.py`) record adopted capabilities, and `capability_interview.py` and `capability_triage.py` support matching user needs to available tools.

**Human-in-the-loop decision.** The `ApprovalGate` in `interface/approval.py`, together with `preapproval_gate.py`, `run_control.py`, and the reporting facilities in `interface/report.py` and `interface/result_delivery.py`, implements the approval card, timeout-fail-closed policy, and approval by reply on messaging surfaces. `model_client.py` documents approval-gated, credit-aware handling, and `image_guard.py` gates image-related actions. The `security_gate.py` and `security_rules/` directory codify trust boundaries, and `security_probe.py` and `autonomy_metrics.py` measure the agent's own autonomy level.

**DAG workflow generation and reuse.** The `DAG` and `DAGNode` classes, `dag_executor.py`, `dag_store.py`, and `adapt.py` together implement DAG planning with dependencies and deliverables, crash-resume execution, and recall-and-adaptation of prior workflows. `memory/experience.py` stores and retrieves prior runs by goal shape.

Supporting correctness, `verify.py` provides code-based deliverable verification, `budgets.py` and `governor.py` enforce usage caps, `trace.py` records run details for review, and the `evaluation.py` file documents experimental benchmarking infrastructure. The `docs/` directory provides feature breakdowns, installation notes, configuration guidance, usage documentation, security notes, architecture overviews, and a roadmap distinguishing what is built from what is still planned.

## 6. Limitations

The snapshot itself describes Aidon as experimental and under active development, built during a ten-day hackathon. Several limitations are grounded in the repository:

**Incomplete capability coverage.** The roadmap (`docs/ROADMAP.md`) distinguishes built features from post-hackathon plans. Procedural 3D game-asset generation is not yet functional: the available cube, sphere, and cylinder primitives do not produce usable meshes for arbitrary requests such as crates, chairs, or swords. A dedicated live toolset subsystem, separate from sandbox tools, does not yet exist even though individual live tools such as YouTube and webcam are present. A stronger Tier-2 sandbox backend behind the isolation seam is only a spike; Bubblewrap remains the default pending probe results.

**Deterministic plan validation is unplanned.** The roadmap lists a canonical plan format plus cross-file validation—so that plan, ledger, and deliverables must agree by code before approval—as a future item, not a current feature. As a result, plan correctness relies on the existing verification criteria rather than a formal cross-check.

**Model verifier is optional and off by default.** The model-based second opinion is gated behind `_model_verifier_wanted`, meaning code-based verification is the primary (and sometimes sole) correctness check.

**Integration fragility.** The `synapse` and `synapse_client` modules referenced in the runtime are noted as requiring network availability, and some end-to-end capabilities depend on external services (`fish_audio`, `gmail`, `slack`, `playwright`) whose full pipelines may not be fully exercised in the current build.

**Platform and environment constraints.** The setup targets Python 3.12+, Ubuntu 22.04, and NVIDIA-accelerated environments for the host or sandbox. Memory selection prefers local SQLite and FAISS, so large-scale vector retrieval may depend on CPU resources rather than dedicated vector infrastructure unless Qdrant is configured externally.

**No published benchmark evidence.** The snapshot contains no benchmark numbers, accuracy figures, or speed measurements for Aidon's planning, verification, or capability-acquisition pipeline. Whether the system meets any specific quantitative target is therefore not established from the provided material.

## 7. Conclusion

Aidon is an autonomous agent that turns plain-language goals into safe, verifiable, and adaptive workflows. Its architecture combines human-interviewed specification, DAG-based planning, sandbox-first execution with code-based verification, and approval-gated live deployment, while growing its own tools and skills under human oversight. By persisting and adapting successful workflows, Aidon reduces repeated planning effort over time, and by keeping memory, sandboxing, and execution locally controllable, it keeps the user in control of their own data and consent. The system is presented as an experimental, actively developed research showcase, with its design decisions and limitations documented in the repository.

## References

1. **Aidon README.** `README.md` in the OppaAI/Aidon repository (commit `5ecbbdec`, 2026-11-04). Describes the project goals, the four hackathon capabilities, model choices, quickstart instructions, and post-hackathon roadmap.

2. **Aidon source tree.** The `src/` directory layout documented in the pinned snapshot, enumerating the `system`, `memory`, `agentic`, `interface`, `capabilities`, and `social` package groups and their modules.

3. **Aidon core structure (v1 snapshot).** Signature-level documentation of the 24 flow-critical files, including `src/system/main.py`, `src/system/config.py`, `src/system/model_client.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.

4. **Aidon documentation.** The `docs/` directory referenced in the README, including `FEATURES.md`, `INSTALLATION.md`, `CONFIGURATION.md`, `USAGE.md`, `SECURITY.md`, `ARCHITECTURE.md`, and `ROADMAP.md`.

5. **Aidon repository.** GitHub repository at `https://github.com/OppaAI/Aidon`, Apache-2.0 licensed, built for the Meta Global AI Developer Hackathon (October 26 – November 4, 2026).

6. **Aidon demo materials.** `demo/assets/index.html` standalone intro deck and the referenced YouTube demo video, both listed in the README as described deliverables.