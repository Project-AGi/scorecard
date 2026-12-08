# Aidon: A Safe, Verifiable Autonomous Agent for Natural-Language Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent for safe, verifiable goal execution. It accepts a user goal in plain natural language through a command line, WebUI, chat, WhatsApp, Slack, or command-line interface, and attempts to transform that goal into a completed, approved result. Aidon’s pipeline supports several entry modes: Plan mode is the default, Ask mode can conduct a guided interview to produce a verified specification, an attached spec sheet can supply requirements, and Execute mode can proceed directly. The system combines natural-language reasoning, web and YouTube research, hybrid memory recall over past episodes and knowledge, DAG-based planning, sandboxed execution, code-based verification, human approval, live execution with rollback, and learning from successful workflows. Sandboxed work can run on Modal, Docker, a subprocess, or an SSH-connected VM. Before live action, consequential work passes through a human approval gate that fails closed on timeout. Aidon also supports capability growth through tool plugins and skills: plugin code is scanned, sandbox-tested, and adopted only with human approval, while skills follow a lifecycle in which only trusted skills enter planning prompts. Successful workflows are persisted as DAGs and can be recalled and adapted for similar goals. The snapshot describes a local-first, model-backed agent stack with pluggable models, memory stores, execution backends, and interface surfaces, but it does not provide quantitative benchmark measurements for accuracy, latency, cost, or success rate.

## 1. Introduction

Aidon addresses a practical limit of many current AI assistants: users often need to know how to prompt, decompose, verify, and supervise an agent in order to get complex tasks done. Aidon is designed so that a user can give a single goal in natural language, while the system handles research, specification, planning, sandboxed execution, verification, approval, live action, and learning.

The central design goal is not maximum autonomy for its own sake, but autonomy bounded by verification and human consent. Aidon’s README describes the system as an “autonomous AI agent for safe, verifiable goal execution.” Its execution model is deliberately staged: work is planned as a directed acyclic graph, executed in a sandbox, verified by code, approved by a human, and only then performed as a live action. Failed steps are repaired, with a bounded number of attempts, and successful runs can be stored for later reuse.

The snapshot describes a system built during the Meta Global AI Developer Hackathon from October 26 to November 4, 2026. It is marked experimental and under active development. The codebase is organized into several major groups: `src/system` for configuration, model access, and entry points; `src/agentic` for the goal loop, planning, DAG execution, interview, research, verification, and learning; `src/capabilities` for sandbox execution, tools, plugins, skills, search, voice, image, video, and other capabilities; `src/interface` for WebUI, messaging, API, MCP, approval, run control, and scheduling; `src/memory` for storage, embeddings, recall, experience, and retention; and `src/social` for social publishing and YouTube-related features.

Aidon contributes a staged goal-execution architecture that connects natural-language input, interview-based specification, grounded research, DAG planning, sandboxed execution, code-based verification, human approval, live execution, rollback, and learned workflow reuse. Its notable emphasis is on safety and inspectability: the system is designed to explain what it has planned, test unproven work in a sandbox, require approval before live action, and retain evidence and memory across runs.

## 2. Related Work

Aidon belongs to the broader family of autonomous agents that use language models to decompose goals into actions. More general LLM-agent systems often emphasize tool use, planning, memory, and self-correction. Aidon shares these concerns but places stronger structural emphasis on a bounded execution pipeline: a goal becomes a plan, the plan becomes a DAG, the DAG is executed in a sandbox, the result is verified, a human approves, and only then is the work allowed to act in the live environment.

Aidon also relates to work on safe agent execution. In that literature, a common concern is that autonomous systems can take irreversible actions before a human can review them. Aidon addresses this by separating sandbox execution from live execution and by inserting an approval gate before consequential action. The approval mechanism is described as fail-closed on timeout, meaning that if the human does not decide within the configured time, the system does not proceed.

The system also relates to memory-augmented agents and retrieval-augmented generation. Aidon uses local vector and document storage, embeddings, episodic and knowledge collections, hybrid dense/sparse retrieval, and experience records. This allows it to recall past episodes, knowledge, and successful workflows. Unlike purely prompt-based memory, Aidon’s memory layer is integrated with retention, redaction, entity graph, and experience modules, suggesting a design intent to manage long-running agent state.

Finally, Aidon relates to extensible agent platforms that allow agents to acquire new tools or skills. Its plugin and skill system treats capabilities as versioned, inspectable, and approval-gated artifacts. A plugin is not simply injected into the agent; it is scanned, tested, approved, and committed. Skills follow a lifecycle, and only trusted skills are used in planning prompts. This places capability growth under the same safety model as goal execution.

## 3. Method / Architecture

### 3.1 System Overview

Aidon is a local-first agent system. The README states that it has no central Aidon-hosted service: the app and WebUI run on the user’s own computer or server. Local model, memory, and sandbox options keep data on that machine, while optional remote services such as Modal, Fish Audio, Gmail, Slack, or search providers receive data required for their respective features.

The system uses a layered architecture:

- `src/system` provides configuration, model client abstraction, runtime helpers, CLI entry points, and diagnostics.
- `src/agentic` implements the goal loop, mode handling, interview, specification, planning, DAG execution, research, verification, learning, budgets, tracing, and run control.
- `src/capabilities` provides execution and tool capabilities, including sandbox execution, tools, plugins, skills, search, voice, image generation, video, GitHub, email, and other integrations.
- `src/interface` provides user and agent-facing surfaces, including WebUI, messaging, v1 API, MCP, approval, run control, triggers, and scheduler modules.
- `src/memory` provides memory points, stores, embeddings, recall, retention, redaction, entity graph, experience, and knowledge management.
- `src/social` provides one-way social publishing and YouTube search, metadata, transcript, and upload-related modules.

The model layer is abstracted behind a model client interface. The snapshot includes clients for HTTP, native, Meta Model API, and fake responses. The main agentic model is described as Muse Spark Open from the Baseten API. Other models are used for front-end chat, decision routing, embedding, transcription, image generation, segmentation, and text-to-speech. The README describes Muse Spark Open as the reasoning engine for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results.

### 3.2 Goal-Execution Pipeline

The following sequence describes the goal-execution flow from user input to completion, based on the README, source layout, and file signatures in the snapshot.

#### 3.2.1 Goal Intake and Mode Selection

A user provides a goal in plain language. The snapshot shows that goals can be entered through command-line goals, WebUI, chat, messaging surfaces, or API/MCP interface modules. The README states that the same conversation can work in chat, on WhatsApp or Slack, or on the command line.

Aidon supports multiple entry modes:

- **Plan mode** is the default mode.
- **Ask mode** performs a guided interview to fill in missing details and produce a verified spec.
- **Execute mode** can run straight through without the full interview flow.
- An attached spec sheet can also provide requirements.

The goal-runner construction in `src/agentic/loop.py` accepts parameters for mode, question asking, conversation context, resume plan, plugins, execution backend, sandbox, model verifier, semantic router, researcher, trace, budget, approval gate, and other run controls. This indicates that the pipeline is configured at run creation and can resume or continue an existing plan in supported cases.

#### 3.2.2 Interview and Verified Specification

When the goal is underspecified, Aidon can conduct an interview. The `InterviewRunner` in `src/agentic/interview.py` works with the `Spec` representation in `src/agentic/spec.py`. The specification model includes serialization, parsing of a spec sheet, and verification. The README describes Ask mode as producing a verified spec before planning.

This step is important because it separates raw conversation from an executable requirement. Instead of allowing a loose chat history to drive execution directly, Aidon can convert user answers into a spec, parse budget-like fields, and verify the spec before it is used by planning.

#### 3.2.3 Research and Memory Recall

Before or during planning, Aidon can perform research and recall.

The research component is described as producing facts with sources, not merely model assertions. `src/agentic/research.py` defines source and research-report structures and a research routine that can fetch URLs and assemble a report. The README says research includes web search and YouTube, with facts only if a source excerpt contains them. Supporting modules include web search through Tavily or SearXNG, YouTube search, metadata, and transcripts.

Memory recall is handled by the memory framework in `src/memory`. The `Memory` class supports recording and recalling in episodic and knowledge-style collections, conversation history, conversation context, summaries, and hybrid search. The README describes hybrid recall over past episodes and knowledge. The store layer supports SQLite, SQLite+FAISS, Qdrant, and in-memory stores, with dense embeddings from EmbeddingGemma 2 and optional sparse retrieval.

Research and recall are conceptually distinct: research brings in external, sourced material, while recall brings in prior agent experience and stored knowledge. Planning can use both.

#### 3.2.4 Planning as a Directed Acyclic Graph

Aidon plans goals as DAGs, not as loose lists. The `DAG` and `DAGNode` structures in `src/agentic/dag.py` represent nodes with dependencies, and the planning mixin in `src/agentic/planning.py` constructs plans from the goal, failure context, spec, research context, and skill context.

A plan step is associated with deliverables and acceptance criteria. The DAG supports validation, strict validation, topological ordering, conversion to plan steps, and adaptation of saved workflows. The README says plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what “done” means for each step.

The system can also reuse prior successful workflows. `DagStore` in `src/agentic/dag_store.py` persists DAGs, lists them, retrieves them, saves them, and learns from goals and nodes. `adapt.py` and `dag.py` support adapting a saved workflow to a new goal rather than replaying it blindly, using word mappings, generalization, template instantiation, and model-assisted adaptation.

#### 3.2.5 Sandboxed Execution and Repair

Before live action, the plan is executed in a sandbox. `src/capabilities/sandbox.py` defines a sandbox that runs commands in an isolated workdir, with timeout, memory, process, file-size, CPU-time, backend, network, and isolation settings. The README lists Modal Sandbox, Docker, subprocess, and VM-over-SSH as execution options.

The DAG executor in `src/agentic/dag_executor.py` executes DAG nodes, supports checkpoints, partial results, parallel execution where configured, and resume. The README states that work runs in a sandbox first, is verified by code, and only failed steps are repaired, at most three attempts. The run types module defines maximum attempt constants used by the execution flow.

Execution uses tools registered for the run. `src/capabilities/tools.py` describes sandbox tools as the tools the loop executes directly. The `ToolRegistry` dispatches named tools with arguments, within the workdir and sandbox context. Additional capability modules provide tools for search, voice, image, video, GitHub, email, office documents, charts, and other functions.

#### 3.2.6 Code-Based Verification

After sandbox execution, Aidon verifies results by code. `src/agentic/verify.py` implements plan verification, criterion checking, deliverable reading, and extraction helpers for text, PDF, office documents, binary content, and ledger-like data. The module is described as “evidence, not assertion.”

The README says verification can include an optional model second opinion, off by default. This means the primary verification path is deterministic code checking against the plan’s deliverables and acceptance criteria, while model-based verification is an optional auxiliary signal.

#### 3.2.7 Human Approval

Before any live action, the system presents a human approval gate. `src/interface/approval.py` defines `ApprovalGate` and `Decision`. The README describes the approval step as one decision card before any live action, fail-closed on timeout. Approvals can also be given by replying “approve” or “reject” on WhatsApp or Slack.

This gate is central to Aidon’s safety model. The agent may research, interview, plan, sandbox, verify, and repair, but consequential live execution does not happen without human consent. If the approval gate times out, the default behavior is to fail closed.

#### 3.2.8 Live Execution and Rollback

After approval, Aidon executes only what was approved. The README states that live execution is followed by verification, with rollback on failure. The snapshot includes execution, repair, plan execution, and run finalization modules in `src/agentic` and `src/capabilities`, indicating that live action is a separate phase from sandbox execution.

This distinction is important: the sandbox establishes that the work can be completed in a controlled environment; verification checks the result; approval grants consent; live execution performs the approved action in the live environment; and rollback is available if the live operation fails.

#### 3.2.9 Learning, Persistence, and Capability Growth

After a successful run, Aidon can persist the DAG and new skills. The learning cycle in `src/agentic/learn_cycle.py` operates over the skill library, and the DAG store can save successful workflows for later recall. Memory records episodes, knowledge, summaries, and other point types. The experience and entity graph modules support sorting, scoring, and retention-related operations.

The README says eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time. This creates a feedback loop: future similar goals can reuse and adapt prior plans rather than starting from scratch.

Capability growth is part of the same loop. The plugin and skill system in `src/capabilities` allows Aidon to draft, sandbox-test, and adopt tools and skills. A tool plugin is described as a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. After adoption, its tools can be used in the current run and later goals. Skills follow a candidate, validated, and trusted lifecycle, with only trusted skills entering plan prompts.

### 3.3 Memory and Retrieval

Aidon’s memory system is built around points organized into collections. The `Memory` class in `src/memory/memory.py` supports recording text, images, short-term memory, episodic memory, knowledge, conversation history, conversation context, summaries, and recall. The store layer in `src/memory/stores.py` provides adapters for in-memory, SQLite, SQLite+FAISS, and Qdrant storage.

Retrieval combines dense vector similarity with sparse or keyword-based signals. The README describes EmbeddingGemma 2 as producing dense embedding vectors, with optional FastEmbed/SPLADE learned sparse retrieval and keyword vectors when sparse retrieval is not enabled. The memory framework also includes retention, redaction, failure lessons, model summary, and recall budget modules, suggesting that memory is intended to be managed over time rather than appended without limit.

Memory is used in the goal pipeline in at least two ways. First, it provides contextual recall for planning, including past episodes and knowledge. Second, it stores outcomes and experiences learned from runs, including successful workflows and skill-related evidence.

### 3.4 Safety, Budgets, and Governance

Aidon includes governance modules that constrain agent behavior. `src/agentic/governor.py` defines a governor with file-based caps and fail-closed behavior. It can check and record calls, tokens, and learning events per conversation. `src/agentic/budgets.py` and related run-control modules suggest that budgets and run constraints are part of the execution environment.

The approval gate, sandbox isolation, plugin scanning, skill lifecycle, and governor together form a layered safety model:

- The sandbox limits what code and commands can do during planning and testing.
- Verification requires code-checkable evidence.
- The approval gate requires human consent before live action.
- The approval gate fails closed on timeout.
- Plugins are scanned and approved before adoption.
- Skills must reach trusted status before entering plan prompts.
- The governor bounds calls, tokens, and learning activity.

The README describes this as keeping a human in the loop for decision: every consequential action passes through human review and approval before it goes live, with verification and rollback on failure.

## 4. Evaluation

The snapshot supports a descriptive evaluation of what Aidon can do, but it does not provide quantitative benchmark results. There are no reported accuracy scores, success rates, latency measurements, token cost measurements, wall-time comparisons, or head-to-head results against other systems in the snapshot. The evaluation below is therefore functional rather than empirical.

### 4.1 Natural-Language Goal Input

Aidon can accept goals in plain natural language. The README describes the system as allowing users without programming or AI experience to drive an autonomous agent by talking to it. The source tree includes command-line, WebUI, messaging, API, and MCP interface modules, and the README states that the same conversation can work in chat, on WhatsApp or Slack, or on the command line.

### 4.2 Interview and Specification

Aidon can use an interview to fill in missing details and produce a verified specification. The snapshot includes an interview runner, spec-sheet parsing, spec verification, and an attached spec-sheet path. This allows the system to convert chat answers into a structured goal representation before planning.

### 4.3 Research and Recall

Aidon can perform web and YouTube research and recall prior episodes and knowledge. The research module is designed to produce sourced facts, and the memory system supports hybrid retrieval over dense and sparse signals. The README emphasizes that facts are limited to those contained in source excerpts, which supports groundedness over free model assertion.

### 4.4 DAG Planning

Aidon represents plans as DAGs with dependencies, deliverables, and acceptance criteria. The DAG implementation supports validation, topological ordering, adaptation, and persistence. This allows the system to reason over workflow structure rather than only over a flat sequence of actions.

### 4.5 Sandboxed Execution

Aidon can execute plans in a sandbox before live action. The sandbox supports isolated workdirs, resource limits, network controls, and multiple backends, including Modal, Docker, subprocess, and SSH-connected VMs. The executor supports node execution, checkpoints, partial results, and resume.

### 4.6 Verification and Repair

Aidon verifies sandbox results by code. The verification module checks deliverables and criteria, with extraction support for text and document artifacts. The README states that only failed steps are repaired, at most three attempts. An optional model verifier is available but off by default.

### 4.7 Human Approval and Live Execution

Aidon requires human approval before live action. The approval gate is fail-closed on timeout, and approvals can be given through messaging surfaces. Live execution is limited to approved work, and failure can trigger rollback.

### 4.8 Learning and Workflow Reuse

Aidon can persist successful workflows and skills. The DAG store, skill lifecycle, memory records, and learning cycle allow future runs to recall and adapt prior successful work. The README says this can reduce repeated planning work over time.

### 4.9 Capability Growth

Aidon can grow its own capabilities through tools and skills. Plugins are directories with manifests and module files. They are scanned for unsafe patterns, sandbox-tested, and adopted only on human approval. Skills follow a lifecycle, and only trusted skills enter planning prompts. This means new capabilities are not executed immediately by default; they enter the agent’s usable tool set through a controlled path.

### 4.10 Model and Backend Configurability

Aidon supports configurable models and backends. The main agentic model, front-end chat model, decision model, embedding model, transcription model, image model, segmentation model, and TTS provider are described as separate components. The snapshot includes clients and configuration structures that allow different endpoints and model names to be configured.

### 4.11 What the Snapshot Does Not Measure

The snapshot does not provide measured performance. It does not report:

- How often goals are completed successfully.
- How often interviews produce useful specs.
- How often sandbox verification passes.
- How often approval is granted.
- How often live execution succeeds without rollback.
- How much token usage is reduced by DAG reuse.
- How long runs take.
- How well plugin scanning detects unsafe code.
- How well memory recall improves later planning.

Therefore, Aidon’s described capabilities should be understood as architectural claims supported by the snapshot, not as empirically validated performance results.

## 5. Limitations

Aidon has several limitations grounded in the snapshot.

### 5.1 Experimental Status

The README identifies Aidon as experimental and under active development. It was built during a ten-day hackathon window, and not all planned agentic capabilities are implemented yet. This means the system should be treated as a prototype rather than a mature production platform.

### 5.2 No Quantitative Evaluation in the Snapshot

The snapshot does not include benchmark numbers, accuracy figures, latency measurements, or cost measurements. As a result, the paper cannot claim that Aidon is faster, more accurate, cheaper, or more reliable than other agents. Its evaluation is descriptive.

### 5.3 Human Approval Is Required for Live Action

Aidon’s safety model depends on a human approving consequential actions. This is a feature, but it also limits full autonomy. If the human is unavailable past the approval timeout, the gate fails closed and the run does not proceed to live action.

### 5.4 Verification Is Code-First and Model Verification Is Optional

The primary verification path is code-based. This is safer and more inspectable, but it requires that the plan’s deliverables and criteria be checkable by code. An optional model verifier is available but off by default, so large-scale model-judged verification is not the default safety mechanism.

### 5.5 Plugin and Skill Adoption Are Gated

Capability growth is not automatic. Plugins must be scanned, tested, and approved. Skills must move through a lifecycle before becoming trusted. This improves safety, but it means the agent cannot simply invent and use an arbitrary new capability without going through the adoption path.

### 5.6 External Service Dependencies

Although Aidon is local-first, many features depend on external services: model inference endpoints, search providers, YouTube, Gmail, Slack, Fish Audio, Modal, and other integrations. These services require configuration and credentials, and they introduce network and vendor dependencies when used.

### 5.7 Memory Management Is Complex but Not Perfect

Aidon includes retention, redaction, scoring, and budget modules, but memory systems generally face trade-offs among recall, privacy, staleness, and storage growth. The snapshot describes the mechanisms, but it does not provide measurements of how well memory improves future runs or how well retention prevents growth.

### 5.8 Post-Hackathon Features Are Not Fully Built

The README lists future directions that are not fully implemented. These include stronger procedural 3D game-asset generation, a dedicated live toolset, a stronger sandbox backend spike, deterministic plan validation across plan, ledger, and deliverables, and a biological simulation layer. The snapshot indicates that small parts of some future items may exist, but the full capabilities are not present.

### 5.9 Deterministic Plan Validation Is Not Fully Present

The snapshot includes validators and plan-related modules, but the README lists “deterministic plan validation” as a post-hackathon item, with a canonical plan format plus a cross-file validator so plan, ledger, and deliverables must agree by code before approval. This suggests that fully deterministic cross-artifact plan validation is not yet complete.

## 6. Conclusion

Aidon is an experimental autonomous agent that attempts to make complex goal execution safer and more accessible. It allows users to provide goals in natural language, optionally interviews them into verified specs, researches and recalls relevant context, plans as DAGs, executes in a sandbox, verifies by code, asks for human approval, executes approved live actions with rollback, and learns from successful runs.

Its main contribution is the staged pipeline: research, planning, sandboxing, verification, approval, live execution, and learning are treated as distinct phases with distinct artifacts and controls. Capability growth is also integrated into the same safety model: tools and skills are scanned, tested, approved, and promoted through a lifecycle before they influence planning.

The snapshot presents Aidon as a local-first, model-backed, extensible agent system, but it does not provide quantitative evidence of performance. Its value in the current snapshot is architectural: a concrete design for safe, verifiable, human-approved goal execution with memory, workflow reuse, and controlled capability growth.

## References

1. **Aidon README** — Pinned snapshot of the Aidon codebase, commit `5ecbbdec`, dated 2026-11-04. Includes the project description, hackathon context, capability summary, model overview, supporting stack, quickstart, documentation guides, layout, and future directions.

2. **Aidon source tree snapshot** — Pinned snapshot of the `src/` layout, showing the module groups `src/system`, `src/memory`, `src/agentic`, `src/interface`, `src/capabilities`, and `src/social`, along with the individual flow-relevant modules.

3. **Aidon core structure snapshot** — Pinned snapshot of signatures for flow-critical files, including entry points, model clients, runtime helpers, goal loop, interview, spec, research, planning, DAG, DAG executor, plan run, verification, verification helpers, DAG store, learning cycle, governor, memory, stores, sandbox, tools, plugins, skill lifecycle, and approval gate.

4. **OppaAI/Aidon repository** — The Aidon repository referenced by the pinned snapshot, including its README, license, documentation guides, and source layout.