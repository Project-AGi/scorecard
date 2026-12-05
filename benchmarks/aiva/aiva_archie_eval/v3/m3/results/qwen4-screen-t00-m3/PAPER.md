# Aidon: A Human-Approved, Verifiable Goal-Execution Agent with Self-Extending Tools and Learned Workflow Graphs

## Abstract

Aidon is an experimental autonomous AI agent for safe, verifiable goal execution, written from scratch during a ten-day hackathon (October 26 – November 4, 2026). A user states a goal in plain natural language — in a web chat, on WhatsApp or Slack, or on the command line — and Aidon carries it through a fixed pipeline: mode selection, optional interview, research and memory recall, plan construction, sandboxed execution, code-based verification, human approval, live execution, and learning. Plans are represented as directed acyclic graphs of steps carrying dependencies, deliverables, and acceptance criteria rather than as loose lists, and are executed by a checkpointed DAG executor that can resume after interruption. Work runs first in a sandbox (Modal, Docker, subprocess, or a VM over SSH) with resource limits; deliverables are verified by reading them with code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most three attempts. Every consequential action passes a single approval card that fails closed on timeout. Aidon can also draft, sandbox-test, scan, and — only on human approval — adopt new tools and plugins, and it persists successful workflow DAGs so that similar future goals can be recalled and adapted instead of re-planned. This paper describes the architecture as evidenced by a pinned snapshot of the repository (commit `5ecbbdec`), its README, source tree, and the signatures of 24 flow-critical modules. The snapshot contains no benchmark results; none are reported here.

## 1. Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or how to guide a model through the necessary steps. Aidon's stated response to that problem is to let the agent itself work out the workflow for completing a user's goal, while using as little time and as few tokens as possible. The user expresses a goal in natural language; the agent plans, builds the capabilities it needs, and validates its work.

Three properties distinguish Aidon from a plain prompt-and-respond assistant, and all three are visible in the snapshot:

1. **Verifiability.** Completion is not a model's assertion. `src/agentic/verify.py` reads deliverables from the run workdir — including PDF, Office, and generic binary text extraction — and checks acceptance criteria in code, with helpers for currency totals, shopping-item criteria, and exact-content criteria. A model verifier exists as an optional second opinion and is off by default.
2. **Human consent.** `src/interface/approval.py` exposes an `ApprovalGate` with a single `ask(kind, title, body)` entry point and a `Decision` type. The README states that the approval card fails closed on timeout, and that approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.
3. **Learned, reusable structure.** Plans are DAGs (`src/agentic/dag.py`), successful workflows are saved to a file-based DAG library (`src/agentic/dag_store.py`), and saved workflows can be generalized and re-instantiated for a new goal (`src/agentic/adapt.py`) rather than replayed blindly.

A fourth property is capability growth: Aidon can draft tools and plugins, test them in the sandbox, scan them for unsafe patterns, and adopt them only after human approval (`src/capabilities/plugins.py`, `plugin_scan.py`, `skill_lifecycle.py`).

This paper is a description, not an empirical study. The evidence base is a pinned snapshot: the README, the `src/` tree, and the signatures (imports, classes, functions — no bodies) of 24 flow-critical files. Where the snapshot gives no measurement, this paper says so rather than supplying one.

## 2. Related Work

The snapshot contains no bibliography, and this paper therefore does not cite specific external papers, authors, or venues. Instead, Aidon is positioned against broad, general categories of agent design that are visible in the surrounding landscape of AI tooling.

**Prompt-driven chat assistants.** The dominant interface is a conversational turn in and text out. Aidon shares the conversational surface — indeed a local Llama 3.2 served through Ollama handles lightweight front-end chat turns — but treats a user utterance as a *goal* to be executed rather than a question to be answered, and routes it through planning, execution, verification, and approval stages.

**Autonomous tool-using agent loops.** A common pattern is a reasoning loop that selects tools until a task appears complete. Aidon contains such a loop (`run_react` in `src/agentic/loop.py`) and a `ToolRegistry` described in its own docstring as "the only tools the loop executes directly," but the loop is bounded by explicit structure: a plan with deliverables and criteria, a repair budget (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`), a replan budget (`MAX_REPLANS`), and a governor with per-conversation caps on calls, tokens, and learns.

**Workflow and graph planners.** Representing a plan as a DAG with dependencies makes "what depends on what" and "what done means" explicit. Aidon's `DAG` type supports validation, strict validation, topological ordering, level computation, node modification and reordering, and conversion to plan steps; its executor supports parallel execution and crash-resume checkpoints.

**Retrieval-augmented memory.** Aidon implements hybrid dense/sparse retrieval over SQLite (optionally with FAISS) or Qdrant, with reciprocal-rank fusion, retention decay, and promotion from episodic to long-term storage. Notably, its research module is explicitly source-grounded: the README states that facts are recorded "