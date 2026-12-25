# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent that takes a single goal expressed in plain natural language and drives it to completion while keeping a human in the loop. Rather than requiring users to write prompts or orchestrate steps, Aidon plans its own workflow, builds the capabilities it needs, and validates its own work before anything goes live. The execution pipeline proceeds in order: a goal is received across a chat, WhatsApp, Slack, or command-line interface; the agent selects a mode (default Plan, an interview-driven Ask mode that produces a verified spec, or a straight Execute mode); it researches with sourced facts and recalls past workflows; it constructs a plan as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria; it executes in an isolated sandbox (Modal, Docker, subprocess, or a VM over SSH); it verifies results by code, repairing only failed steps at most three times; it presents a single human approval card before any live action, failing closed on timeout; it executes only what was approved, verifying and rolling back on failure; and finally it persists the DAG and any new skills so that a later, similar goal can recall and adapt a prior workflow. Capability growth is itself governed: tools and skills are drafted, sandbox-tested, scanned for unsafe patterns, and adopted only on human approval, with skills following a candidate, validated, trusted lifecycle. A file-based governor enforces budget caps and fails closed. Memory is a hybrid SQLite + FAISS (or Qdrant) store with an EmbeddingGemma 2 embedder. The system was built from scratch during a ten-day hackathon using Meta models for reasoning and optional image and speech-to-text, alongside supporting local and hosted services, and it runs entirely on the user's own machine or server with no central Aidon-hosted service.

## 1. Introduction

Many people want to use AI to accomplish complex tasks, yet they often do not know how to write effective prompts or guide a model through the sequence of steps a task requires. This gap between intent and execution is the problem Aidon addresses. Its thesis is simple: let the agent itself figure out the workflow needed to complete a user's goal, while using as little time and tokens as possible.

Aidon contributes an end-to-end goal-execution agent with four properties that it showcases. First, natural language and interview are the source input: goals arrive in plain language, and the agent can interview the user to fill in missing details, so people without programming or AI experience can drive it by talking. Second, it grows its own capabilities: it drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows, including niche ones tailored to a user's task. Third, it keeps a human in the loop for decision: every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so that autonomy never outruns the owner's consent. Fourth, it generates a DAG of workflows after successful runs and can recall and adapt them to similar goals, reducing repeated planning work over time.

The system is experimental. All code was written during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), and not all planned agentic capabilities are implemented. The following describes what the snapshot shows, honestly, without inventing capabilities, numbers, or claims that are not present.

## 2. Related Work

Aidon sits within several broad lines of work in autonomous agents, and it is useful to describe these generally without overclaiming novelty against specific prior systems.

**LLM agents and agentic loops.** A large body of work uses large language models as control loops that interleave reasoning with tool use, most visibly in "act-observe" style loops that reason about a situation, call a tool, observe the result, and repeat. Aidon's central loop follows this pattern: a reasoning model plans, calls sandbox tools, observes verification results, and replans.

**Sandboxed and isolated execution.** A recurring safety concern in agentic systems is that autonomous code execution can have side effects. Isolated execution sandboxes — container-based, capability-limited, or resource-capped environments — are a common mitigation. Aidon runs work in an isolated sandbox with configurable resource limits and a choice of backends before anything is considered live.

**Human-in-the-loop approval.** To keep autonomy bounded by consent, many systems surface decisions for human sign-off before irreversible actions. Aidon's approval gate presents a single decision card before live actions and fails closed on timeout, and it supports approval by replying on messaging channels.

**Workflow and DAG planning.** Some agent frameworks represent plans as graphs with dependencies rather than flat to-do lists, so the agent knows what depends on what and what "done" means per step. Aidon represents plans as DAGs with deliverables and acceptance criteria.

**Memory, retrieval, and learning.** Retrieval-augmented memory and the persistence of past experiences to speed later work are common in long-running agents. Aidon stores episodic and knowledge memory in a hybrid vector store and can recall and adapt past workflows. The idea of agents that create and adopt their own tools and skills, subject to safety scanning and approval, is also emerging.

Aidon combines these ideas into one pipeline. It does not claim to surpass any single prior system; the snapshot documents that it is a hackathon-built prototype.

## 3. Method / Architecture

Aidon is organized as a modular Python codebase under `src/`, grouped into six areas: `system` (configuration, model client, entry point), `memory` (stores, embeddings, knowledge, experience), `agentic` (goal loop, DAG, adaptation, interview, validation, budgets, research), `interface` (WebUI, messaging, API, MCP, approval, run control), `capabilities` (sandbox, tools, plugins, search, voice, image, email, and more), and `social` (publishing and YouTube). The entry point is `src/system/main.py`, which wires together the configuration, the goal loop, the sandbox, and the model client.

The goal-execution pipeline, in order, is as follows.

**1. Goal intake across channels.** A goal arrives in plain natural language through one of the supported surfaces: the WebUI, WhatsApp, Slack, or the command line. The same conversation works on any of them. A `ModelClient` provides one interface behind which any model can sit, including hosted Meta Model API clients and local HTTP clients.

**2. Mode selection.** The agent chooses how to proceed. Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified spec before planning. A user can also attach a spec sheet to provide requirements, or run straight through in Execute mode.

**3. Interview to a verified spec (Ask mode).** The `InterviewRunner` conducts a chat-based interview to fill in missing details. It builds a `Spec` object, which can be verified, and can render a Markdown spec sheet. An attached spec sheet can be parsed and approved directly. The interview is designed so that people without programming or AI experience can drive the agent simply by talking.

**4. Research and recall.** Before planning, the agent can research with sourced facts rather than model assertions: a `Researcher` fetches URLs, produces a `ResearchReport` with `Source` citations, and can consult YouTube. It also performs hybrid recall over past episodes and knowledge, returning facts only when a source excerpt contains them.

**5. Planning as a DAG.** The plan is constructed as a directed acyclic graph, not a loose list. Each node is a step with a deliverable and acceptance criteria, and nodes carry dependencies. The DAG supports validation, topological ordering, level computation, path relativization to a run directory, and adaptation from past experiences. Plans can be replanned after research.

**6. Sandbox execution.** Steps run in an isolated `Sandbox`, which runs a command in a workdir with configurable resource limits (memory, CPU, file size, time) and a choice of backend: Modal Sandbox, Docker, subprocess, or a VM over SSH. A `ToolRegistry` exposes the sandbox tools that the loop executes directly, and tools are confined to the workdir.

**7. Verification by code.** After execution, results are verified by code, not by assertion. The verifier checks deliverables against acceptance criteria (for example, budget/currency criteria, exact-content criteria, and shopping-item criteria) and can read back deliverable files. An optional model second opinion is available but off by default.

**8. Repair of failed steps.** Only failed steps are repaired, at most three attempts. Repair is coordinated at the plan level, and the DAG executor supports crash-resume checkpoints so a run can resume rather than restart.

**9. Human approval before live action.** Before any live action, the agent presents a single decision card through the `ApprovalGate`. The card fails closed on timeout, and approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. Nothing unproven goes live.

**10. Live execution with rollback.** Only what was approved is executed live. Live actions are verified, and on failure the system rolls back. A governor enforces budget caps (maximum calls, tokens, and learns per conversation per day) and fails closed.

**11. Learning and reuse.** After a successful run, the DAG and any new skills are persisted. Successful workflows can be recalled and adapted to similar goals: the agent generalizes a saved workflow into a template and instantiates it for a new goal, rather than replaying it blindly. An idle self-improvement cycle runs over the skill library.

**Capability growth (tools and skills).** Tools and skills are created through a governed lifecycle. A tool plugin is a directory with a manifest and module files. It is drafted, sandbox-tested, and scanned for unsafe patterns (secrets, dangerous constructs, size limits). It is adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts. A governor bounds how much learning happens per day.

**Memory and knowledge.** Memory is a hybrid framework: text and images are turned into dense embeddings with EmbeddingGemma 2 (loaded locally through Sentence Transformers and PyTorch), and points are stored in SQLite + FAISS, plain SQLite, or Qdrant, with hybrid dense/sparse ranking. Episodic, short-term, and long-term memory, an entity graph, a knowledge base, and redaction are supported.

**Models.** The main agentic reasoning engine is Muse Spark Open, served through the Baseten API. Optional Muse Image 1.0 generates and edits images, and Muse Voice Transcribe provides speech-to-text. Llama 3.2, served locally through Ollama, handles the front-end chat experience. A Clef 9B decision model handles compact routing and ranking. Fish Audio provides text-to-speech output.

## 4. Evaluation

The snapshot provides no benchmark numbers, accuracy figures, or measured speed, so the evaluation below describes what Aidon can do from the code and documentation alone, without inventing measurements.

**Functional scope.** Aidon accepts a goal in natural language and drives it through planning, sandbox execution, verification, approval, live execution, and learning. It supports four input channels (WebUI, WhatsApp, Slack, CLI) and three modes (Plan default, Ask interview, Execute). It can research with sourced facts and YouTube, and it can recall and adapt past workflows.

**Safety and control features.** The snapshot shows a sandbox with resource limits and multiple backends, code-based verification with an optional model second opinion, a three-attempt repair cap, a fail-closed approval gate with timeout and messaging-channel approval, rollback on live failure, and a file-based governor with per-conversation caps. These are structural capabilities present in the signatures, not measured guarantees.

**Capability growth.** The snapshot shows a plugin and skill system with sandbox testing, unsafe-pattern scanning, human-approval adoption, and a candidate → validated → trusted skill lifecycle, plus an idle self-improvement cycle.

**Memory.** The snapshot shows a hybrid memory store with dense and sparse retrieval, image recording, an entity graph, and a knowledge base, with automatic backend selection preferring SQLite + FAISS and falling back to Qdrant or plain SQLite.

**What is not measured.** The snapshot gives no numbers for task success rate, plan quality, verification accuracy, token or cost savings, latency, or recall precision. The README explicitly notes the project is experimental and built in a ten-day hackathon, with components still being tested as features are added. Any quantitative evaluation would need to be run against the deployed system rather than inferred from the snapshot.

## 5. Limitations

Several limitations are grounded in the snapshot itself.

**Experimental, incomplete implementation.** Aidon was built during a ten-day hackathon, and the README states that not all planned agentic capabilities are implemented yet. Components are still being tested as features are added and deployed.

**No quantitative evaluation.** The snapshot provides no benchmark numbers, accuracy figures, or speed claims. Capabilities are described structurally, not measured.

**Governed autonomy, not full autonomy.** Every consequential action requires human approval, and the approval card fails closed on timeout, so the agent cannot complete fully autonomous runs without a human present. Work also runs in a sandbox first and is verified by code, and only failed steps are repaired, at most three times.

**Capability growth is gated.** Tools and skills are adopted only on human approval, and skills must reach the trusted state before entering plan prompts, so capability expansion is deliberately slow and consent-bound rather than automatic.

**Model and service dependencies.** The reasoning engine and several optional features depend on hosted services (Baseten, Modal, Fish Audio, and others) with their own credentials, while the front-end chat depends on a local Ollama instance. These are external dependencies, not self-contained.

**Planned-but-unbuilt work.** The roadmap lists items not in the repository, including procedural 3D game-asset generation, a dedicated live toolset, a stronger sandbox backend spike, deterministic plan validation, and a biological simulation layer. For example, primitive 3D shapes exist but an arbitrary crate, chair, or sword yields no usable mesh yet.

**No central service.** Aidon runs on the user's own machine or server; selecting Modal sends the sandbox workdir to Modal, and integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers, so keys and data leave the local configuration.

## 6. Conclusion

Aidon is an experimental autonomous agent that turns a single natural-language goal into a completed task while keeping a human in the loop. Its contribution is an integrated pipeline — natural-language and interview intake, sourced research and workflow recall, DAG-based planning, isolated sandbox execution, code-based verification, bounded repair, a fail-closed approval gate, live execution with rollback, and persistence of successful workflows for future reuse — together with a governed capability-growth system in which tools and skills are sandbox-tested, scanned, and adopted only on human approval. Built from scratch during a ten-day hackathon around Meta's reasoning, image, and speech models plus supporting local and hosted services, Aidon demonstrates a coherent architecture for safe, verifiable goal execution. It is not yet a measured or complete system, and its honest standing is that of a prototype with a clear direction rather than a benchmarked product.

## References

1. **Aidon README.** The project's primary document at https://github.com/OppaAI/Aidon, describing the four hackathon capabilities, the model and supporting stack, the `src/` layout, the quickstart, and the post-hackathon roadmap. Commit 5ecbbdec, 2026-11-04.
2. **Aidon source tree (TREE).** The `src/` layout listing, grouping code into `system`, `memory`, `agentic`, `interface`, `capabilities`, and `social`, with `vendor` and `static` excluded.
3. **Aidon core structure (STRUCTURE).** The signature-level snapshot of 24 flow-critical files, including `system/main.py`, `system/model_client.py`, `system/config.py`, `system/runtime.py`, `agentic/loop.py`, `agentic/interview.py`, `agentic/spec.py`, `agentic/research.py`, `agentic/planning.py`, `agentic/dag.py`, `agentic/dag_executor.py`, `agentic/plan_run.py`, `agentic/verify.py`, `agentic/dag_store.py`, `agentic/learn_cycle.py`, `agentic/governor.py`, `memory/memory.py`, `memory/stores.py`, `capabilities/sandbox.py`, `capabilities/tools.py`, `capabilities/plugins.py`, `capabilities/skill_lifecycle.py`, and `interface/approval.py`.
4. **Aidon documentation set.** The `docs/` guides referenced in the README: `FEATURES.md`, `INSTALLATION.md`, `CONFIGURATION.md`, `USAGE.md`, `SECURITY.md`, `ARCHITECTURE.md`, and `ROADMAP.md`.
5. **Aidon repository.** The full codebase at https://github.com/OppaAI/Aidon, Apache-2.0 licensed, with an optional DeepWiki mirror at https://deepwiki.com/OppaAI/Aidon.