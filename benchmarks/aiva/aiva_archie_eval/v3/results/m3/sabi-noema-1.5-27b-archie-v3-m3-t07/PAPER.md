# Aidon: A Snapshot-Based Account of Safe, Verifiable Goal Execution

## Abstract

Aidon is an experimental autonomous agent framework that turns a natural-language goal into a verified, human-approvable execution workflow. It supports chat, command-line, WhatsApp, and Slack entry points, and can use an interview mode to convert incomplete user input into a verified specification before planning. Aidon plans work as a directed acyclic graph with steps, dependencies, deliverables, and acceptance criteria, then executes in an isolated sandbox with bounded repair attempts. Code-based verification checks produced artifacts against criteria, and consequential live actions pass through a fail-closed human approval gate. The system also persists successful workflows and skills, recalls them for similar goals, and adapts them rather than replaying them blindly. Its stack includes local and remote model clients, hybrid vector memory, plugin and skill lifecycle controls, and a governor for budget and learning limits. This paper describes the architecture and pipeline from the pinned snapshot, without claiming benchmark performance that the snapshot does not provide.

## 1 Introduction

Many users want to use AI to complete complex tasks, but they may not know how to write effective prompts or decompose a goal into the right sequence of operations. Aidon addresses this gap by allowing a user to state a goal in plain language and then having the agent research, plan, sandbox-test, verify, and, where needed, ask for human approval before any consequential live action.

The pinned snapshot presents Aidon as an experimental system built during a short hackathon window. Its central design idea is to make autonomybounded and verifiable: the agent can propose and execute work, but it does so inside an isolated sandbox, checks results against explicit criteria, and requires human approval before live side effects. The snapshot also emphasizes workflow reuse: successful runs can be stored as directed acyclic graphs and skills, then recalled and adapted for later similar goals.

This paper’s contribution is descriptive and architectural. It reconstructs Aidon’s goal-execution pipeline from the README, source tree, and selected file signatures in the pinned snapshot. It does not report benchmark numbers, latency measurements, or accuracy figures, because the snapshot does not provide them.

## 2 Related Work

Aidon belongs to a broader class of language-model-driven agents that combine natural-language understanding, planning, tool use, and execution. More generally, such systems often attempt to reduce the user’s burden by turning a high-level request into a sequence of actions, sometimes with retrieval or memory to carry context across turns.

Aidon’s distinguishing emphasis, as visible in the snapshot, is the combination of structured workflow planning, sandboxed execution, code-based verification, and an explicit human approval gate. It also treats successful workflows as reusable artifacts: rather than treating each goal as a one-off prompt, it stores and adapts past plans. These themes are common in agent research, but the snapshot presents them as an integrated pipeline rather than as separate demonstrations.

This paper does not cite specific external systems or papers. The comparison is kept general because the snapshot itself does not provide a related-work bibliography or experimental comparison.

## 3 Method / Architecture

The following section follows the flow from a user’s goal to completion, using only components and behaviors described in the snapshot.

### 3.1 Entry Points and Runtime Context

A user can provide a goal through the command line, the WebUI, or messaging surfaces such as WhatsApp or Slack. The entry point is implemented in the system layer, with the main CLI in `src/system/main.py` and runtime construction helpers in `src/system/runtime.py`. Configuration is loaded from the environment and `.env` through `src/system/config.py`, and model access is abstracted by clients in `src/system/model_client.py`.

The snapshot lists several model roles: Muse Spark Open as the main agentic reasoning model, Llama 3.2 through local Ollama for lightweight front-end chat, Clef 9B for compact routing and ranking decisions, EmbeddingGemma 2 for embeddings, Muse Image 1.0 for optional image generation, Muse Voice Transcribe for speech-to-text, and Fish Audio for text-to-speech. The architecture does not require all of these for every run; some are optional capabilities.

### 3.2 Goal Intake, Modes, and Specification

Aidon supports three operating modes described in the README: Plan mode is the default; Ask mode performs a guided interview to produce a verified specification; and Execute mode runs straight through. The interview is implemented in `src/agentic/interview.py`, with specification modeling and parsing in `src/agentic/spec.py`.

In Ask mode, the interview runner can ask clarifying questions, record exchanges, and save a verified spec. A user can also attach a spec sheet, which is parsed into the same specification model. The specification includes goal details, constraints, and acceptance-relevant information, and it is verified before planning proceeds. This design allows users without programming or AI experience to drive the agent conversationally.

### 3.3 Research and Context Assembly

Before or during planning, Aidon can gather context from memory and external research. The research module in `src/agentic/research.py` is described as producing facts with sources rather than model assertions. It fetches URLs under configured allowlists and cache settings, and it produces a research report that can inform planning.

Memory is implemented in `src/memory/memory.py` with store adapters in `src/memory/stores.py`. The snapshot supports SQLite, SQLite plus FAISS, and Qdrant as vector-store backends, with automatic selection and configuration overrides. The memory layer records episodic and knowledge points, supports recall, retention, redaction, and conversation context. Planning can therefore draw on past episodes, knowledge, failure lessons, and skill context.

### 3.4 Planning as a Directed Acyclic Graph

Planning is not represented as a loose list. The snapshot’s DAG module, `src/agentic/dag.py`, defines nodes with arguments, deliverables, and dependencies. A DAG can be validated, topologically ordered, converted into plan steps, and adapted from prior experience. The planning mixin in `src/agentic/planning.py` constructs plans and can replan after research.

When a similar past workflow exists, Aidon does not simply replay it. The adaptation module in `src/agentic/adapt.py` maps distinctive words, generalizes nodes, instantiates templates, and adapts tools or skills to the new goal. The DAG store in `src/agentic/dag_store.py` persists eligible successful workflows so they can be recalled and edited later.

### 3.5 Sandboxed Execution and Verification

Execution is coordinated by `src/agentic/plan_run.py` and `src/agentic/dag_executor.py`. The DAG executor supports checkpoints, partial results, parallel execution, and resume after interruption. The sandbox is implemented in `src/capabilities/sandbox.py` and runs commands in an isolated workdir with resource limits, optional network controls, and backend choices. The README lists Modal Sandbox, Docker, subprocess, and SSH-to-VM as supported execution contexts.

Tools are registered and dispatched through `src/capabilities/tools.py` and related dispatch logic. The snapshot emphasizes that sandbox tools are the tools the loop executes directly. Plugin and skill adoption is more restricted: plugins are scanned, sandbox-tested, and adopted only after human approval, while skills follow a candidate, validated, and trusted lifecycle.

Verification is performed by `src/agentic/verify.py`. It checks deliverables against criteria, reads files, extracts text where needed, and evaluates budget, currency, shopping-item, and exact-content criteria. The README adds that only failed steps are repaired, with at most three attempts, and that an optional model second opinion is off by default.

### 3.6 Human Approval and Live Action

Before any consequential live action, the system passes through the approval gate in `src/interface/approval.py`. The gate asks a human decision, fails closed on timeout, and can be answered through chat surfaces such as WhatsApp or Slack. This ensures that autonomy does not outrun the owner’s consent.

After approval, Aidon executes only what was approved, verifies the result, and rolls back on failure. The run loop in `src/agentic/loop.py` ties together planning, execution, verification, finalization, and support logic through mixins, including planning, plan execution, tool dispatch, run support, and finalization.

### 3.7 Learning, Memory, and Governance

After a successful run, Aidon can persist the DAG, new skills, and memory records. The learn-cycle module in `src/agentic/learn_cycle.py` performs idle self-improvement over the skill library, consolidating skills and retiring weak ones under configured limits. The governor in `src/agentic/governor.py` enforces file-based caps on calls, tokens, and learns, and it fails closed when limits are exceeded.

The skill lifecycle store in `src/capabilities/skill_lifecycle.py` records success, failure, and learning events, and it participates in governance checks. Together, these components allow Aidon to grow its capabilities over time while remaining bounded by explicit limits and human approval.

## 4 Evaluation

The snapshot does not provide benchmark numbers, accuracy figures, latency measurements, or comparative experiments. Therefore, this section describes only the capabilities that are observable from the pinned code and documentation.

From the snapshot, Aidon can accept goals through multiple surfaces, interview for missing details, produce a verified specification, research with sourced facts, plan as a DAG, execute in sandboxed environments, verify deliverables by code, require human approval for live actions, and persist successful workflows and skills for later adaptation. It also includes budget and learning governance, memory with hybrid retrieval, plugin scanning and approval, and optional voice, image, video, email, GitHub, search, and social publishing capabilities.

The snapshot explicitly states that Aidon is still under active development and that not all planned agentic capabilities are implemented yet. It also lists post-hackathon ideas that are not fully built, such as arbitrary procedural 3D meshes, a dedicated live toolset subsystem, a stronger sandbox backend spike, deterministic plan validation, and a biological simulation layer. These are described as future directions, not as evaluated capabilities.

Because no measurement methodology or result table is present in the snapshot, no performance claims are made here.

## 5 Limitations

Several limitations are grounded directly in the snapshot.

First, Aidon is experimental. The README states that the codebase was built during a ten-day hackathon and that not all planned agentic capabilities are implemented yet.

Second, the snapshot does not provide empirical evaluation. There are no benchmark scores, accuracy rates, task-success rates, or speed comparisons. Any claim of effectiveness would go beyond the snapshot.

Third, some planned capabilities are explicitly absent or incomplete. The README lists procedural 3D game-asset generation beyond primitives, a dedicated live toolset subsystem, a stronger sandbox backend, deterministic plan validation, and a biological simulation layer as future work.

Fourth, the system depends on external services when configured to use them. Modal, Baseten, Fish Audio, Gmail, Slack, and similar integrations send required data to their providers. The snapshot notes that Aidon has no central Aidon-hosted service and that keys remain in local configuration.

Fifth, autonomy is intentionally constrained. Live actions require approval, sandbox execution is required for work, and repair attempts are bounded. These are safety features, but they also mean the system is not fully unattended for consequential operations.

## 6 Conclusion

Aidon is an experimental autonomous agent framework that connects natural-language goals to structured, sandboxed, verifiable execution. Its pipeline moves from goal intake and optional interview, through research and DAG planning, to sandbox execution, code-based verification, human approval, live action, and learning. The snapshot emphasizes safety and reusability: work is tested before approval, only approved actions go live, and successful workflows are stored and adapted rather than blindly repeated.

This paper has described that architecture from the pinned snapshot without inventing capabilities or measurements. The main contribution is a clear account of how Aidon attempts to make autonomous goal execution safe, verifiable, and incremental within the bounds of its current implementation.

## References

1. Aidon README, pinned snapshot at commit `5ecbbdec`, dated 2026-11-04. This document describes the project’s purpose, hackathon context, modes, model stack, layout, quickstart, and future ideas.

2. Aidon source tree, pinned snapshot at commit `5ecbbdec`. This tree lists the `src/agentic`, `src/capabilities`, `src/interface`, `src/memory`, `src/social`, and `src/system` modules used in this paper.

3. Aidon core structure signatures, pinned snapshot at commit `5ecbbdec`. These signatures provide the class and function names used to reconstruct the goal-execution pipeline, including `GoalRunner`, `InterviewRunner`, `Spec`, `Researcher`, `DAG`, `DAGExecutor`, `Sandbox`, `ToolRegistry`, `ApprovalGate`, and `Memory`.

4. OppaAI/Aidon repository, referenced by the README badge and snapshot metadata. The repository is the source of the pinned documents and code structure described here.