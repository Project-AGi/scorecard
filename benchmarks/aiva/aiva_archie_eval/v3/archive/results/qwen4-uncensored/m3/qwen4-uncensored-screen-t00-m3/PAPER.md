# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution

**A system description and architecture paper, written from a pinned snapshot of the Aidon repository (commit `5ecbbdec`, 2026-11-04).**

---

## Abstract

Aidon is an experimental autonomous AI agent that takes a single goal expressed in plain natural language and carries it through research, planning, sandboxed execution, code-based verification, human approval, live execution, and learning. The system was written from scratch over a ten-day period (October 26 – November 4, 2026) for the Meta Global AI Developer Hackathon and is organized into five source groups: `system` (configuration, model clients, entry point), `agentic` (goal loop, DAG, planning, verification, budgets, trace), `memory` (SQLite + FAISS and Qdrant stores, embeddings, experience, knowledge base), `interface` (WebUI, messaging, v1 API, MCP, triggers, approval, run control), and `capabilities` (sandbox and execution, tools and plugins, search, voice, and domain tools).

A user states a goal in chat, on WhatsApp or Slack, or on the command line. Aidon selects a mode — Plan (default), Ask (a guided interview that produces a verified specification), or Execute — then researches with sources and recalls prior episodes and knowledge. A plan is built as a directed acyclic graph of steps carrying dependencies, deliverables, and acceptance criteria, executed in a sandbox (Modal, Docker, subprocess, bubblewrap, or a VM over SSH), verified by code with an optional model second opinion, and repaired step-by-step for at most three attempts. A single approval card gates any live action and fails closed on timeout. Successful workflows are persisted as DAGs and skills so that later, similar goals can be recalled and adapted rather than replanned. This paper describes the pipeline, the components that implement it, and the limits of what the snapshot supports.

---

## 1. Introduction

A recurring obstacle for people who want to use AI to finish nontrivial work is not the model but the workflow: the user must know how to prompt, decompose, sequence, and check the result. Aidon's stated premise is that the agent should perform that decomposition itself, while spending as little time and as few tokens as possible. The user supplies a goal; the agent supplies the plan, builds the capabilities the plan needs, and validates its own work before anything goes live.

Three design commitments follow from that premise and are visible throughout the snapshot.

**Verification over assertion.** Deliverables are checked by code, not by a model's opinion of itself. `src/agentic/verify.py` reads artifacts out of the run workdir — extracting text from PDFs, Office documents, and binary files — and evaluates acceptance criteria, including currency totals parsed from ledgers and criteria derived from the goal's own wording. A model verifier exists as an optional second opinion and is off by default.

**Consent over autonomy.** Every consequential action passes a human approval gate before it goes live. `src/interface/approval.py` exposes a single `ApprovalGate.ask(kind, title, body)` returning a `Decision`, with a timeout policy that fails closed. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.

**Learning over repetition.** Plans are DAGs, not loose lists. `src/agentic/dag_store.py` persists them, `src/agentic/adapt.py` generalizes and reinstantiates saved workflows for new goals, and `src/capabilities/skill_lifecycle.py` moves skills through a candidate → validated → trusted lifecycle in which only trusted skills enter plan prompts.

The contributions of this paper are descriptive rather than empirical: a walkthrough of Aidon's goal-execution pipeline in run order, an account of the components that implement each stage, and an honest statement of what the pinned snapshot does and does not establish. The snapshot contains no benchmark results, no accuracy figures, and no latency measurements, and this paper reports none.

---

## 2. Related Work

Aidon sits among several broad families of approach to autonomous agents. The comparison below is deliberately general; the snapshot supplies no citations to external systems, and none are invented here.

**Conversational assistants with tool use.** The dominant pattern is a chat loop in which a model is given a tool schema and emits tool calls until it answers. Aidon's loop contains such a path — `run_react(client, messages, tools)` in `src/agentic/loop.py` — but treats it as one component rather than the whole system: the ReAct path is a fallback surface, while the primary path is plan-then-execute.

**Planner–executor architectures.** A planner produces a structured plan and an executor runs it. Aidon's plan is a DAG with explicit dependencies, deliverables, and acceptance criteria, executed by `DAGExecutor` in topological order with optional parallelism and crash-resume checkpoints. The distinguishing feature relative to a plain plan list is that the graph is both executable and *editable*: `DAG` supports `add`, `remove`, `modify`, `reorder`, `validate`, and `validate_strict`, and `adapt_dag` rewrites a stored graph for a new goal.

**Agent memory and retrieval.** Vector-store-backed memory over episodes and knowledge is common. Aidon's memory layer is hybrid: dense embeddings from EmbeddingGemma 2, optional learned sparse retrieval (FastEmbed/SPLADE) with keyword vectors as the fallback, reciprocal-rank fusion in `_rrf`, cosine ranking, retention-based pruning with decay and grace protection, and promotion from episodic to long-term storage. Backends are SQLite+FAISS, Qdrant, or plain SQLite, chosen automatically with fallbacks.

**Sandboxed code execution.** Running agent-generated