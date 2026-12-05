# Aidon: Safe, Verifiable Goal Execution for a Conversational Autonomous Agent

**Technical report — described from a pinned source snapshot (commit `5ecbbdec`, 2026-11-04)**

---

## Abstract

Aidon is an experimental autonomous AI agent that takes a single goal in plain natural language and carries it through research, planning, sandboxed execution, verification, human approval, live execution, and learning. It is designed for users who can state what they want but do not want to write prompts or hand-drive the intermediate steps. Aidon is reached through a WebUI, a conversational command-line client, WhatsApp, Slack, a v1 HTTP API, and MCP endpoints. A goal enters a mode-selection stage: Plan mode (default), Ask mode (a guided interview that fills missing details and produces a verified specification), a user-attached spec sheet, or Execute mode, which runs straight through. The agent then recalls past episodes and knowledge from a hybrid vector/keyword store and performs web and YouTube research whose facts are admitted only when a fetched source excerpt contains them. A plan is built as a directed acyclic graph of steps carrying dependencies, deliverables, and acceptance criteria. The DAG executes in an isolated backend — Modal sandbox, Docker, local subprocess with bubblewrap-style resource limits, or a VM over SSH — and each step is verified by code that reads the actual deliverable, with an optional model second opinion that is off by default. Only failed steps are repaired, at most three attempts. A single approval card then gates live action and fails closed on timeout. Approved steps execute live with verification and rollback. Successful workflows are persisted as DAGs and skills, so a similar future goal is recalled, adapted by a word-mapping and generalization pass, and re-executed rather than re-planned. This paper describes the system as it exists in the snapshot, inventories its capabilities, and states what the snapshot does and does not measure.

---

## 1. Introduction

Autonomous agents are usually presented through a prompt: the user supplies instructions, the agent supplies actions, and the quality of the outcome depends heavily on how well the user decomposed the task in advance. Aidon's stated premise is the opposite. Many people can state a goal — "plan a dinner for two" is the example used in the repository's own quickstart — but cannot or do not want to write the workflow that would accomplish it. Aidon therefore treats workflow construction as the agent's problem, not the user's, while treating *consent* and *evidence* as the user's and the code's respectively.

Three commitments shape the design visible in the snapshot.

First, **natural language as the only required input**. A goal arrives as chat text, a voice transcription, an attached spec sheet, or a CLI argument. When the goal is underspecified, an interview stage asks questions in conversation rather than presenting structured cards, and the answers are folded into a `Spec` object that has its own `verify()` method and a Markdown rendering (`spec_sheet`, `spec_sheet_md`, `SPEC_SHEET_TEMPLATE`, `PLACEHOLDERS`). The spec is a first-class artifact: it is parsed from attached sheets (`parse_spec_sheet`), prefilled from previous runs (`_prefill`), and saved (`_save_spec`).

Second, **verification by code rather than by assertion**. The verifier module reads deliverables out of the run workdir — PDF literal strings, office document text, binary text, zip/zlib-compressed content — and evaluates acceptance criteria against what is actually on disk, including specialized checks for currency totals in ledgers, requested shopping items, and requested exact content. The repository's phrasing is "evidence, not assertion." A model verifier exists as an optional second opinion and is off by default.

Third, **a human decision point before anything goes live**. Sandbox work is cheap and repeatable; live work is not. Aidon separates them with an `ApprovalGate` that asks one question per consequential action and fails closed when the human does not answer in time.

The repository documents four headline capabilities, each of which maps onto code in the snapshot: natural-language and interview input; self-generated tools and skills; human-in-the-loop approval with verification and rollback; and DAG representation of workflows with recall and adaptation of successful runs.

Aidon was written from scratch during a ten-day hackathon (October 26 – November 4, 2026) and is labelled experimental. The paper is accordingly a snapshot description, not a benchmark report: the pinned tree contains measurement modules (`benchmark.py`, `eval.py`, `metrics.py`, `autonomy_metrics.py`, `counting.py`, `trace.py`) but the snapshot contains no results from them, and §4.3 says so explicitly.

---

## 2. Related Work

Aidon sits at an intersection of several families of agent design. We describe them generally; the snapshot supplies no citations, and none are invented here.

**Prompt-driven tool-calling loops.** The dominant pattern is a chat model with a tool registry, iterating until it stops calling tools. Aidon contains exactly this at its base layer — `run_react(client, messages, tools)` in `src/agentic/loop.py` and a `ToolRegistry` whose docstring says it holds "the only tools the loop executes directly" — but uses it as a component rather than as the whole architecture. The surrounding machinery (spec, DAG, verifier, approval gate) sits above and below the loop.

**Plan-then-execute architectures.** A family of systems asks the model for a plan and then executes it. Aidon's plan is not a list: `DAGNode` and `DAG` carry dependencies, deliverables, acceptance criteria, levels (`compute_levels`), a topological order, and both lenient and strict validation. `DAG.to_plan_steps()` bridges the graph back to the step list the executor consumes