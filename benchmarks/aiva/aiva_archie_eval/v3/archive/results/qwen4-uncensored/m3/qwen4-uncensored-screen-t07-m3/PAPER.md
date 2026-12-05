# Aidon: Safe, Verifiable Goal Execution with a Human Approval Gate, Code-Based Verification, and a Learned DAG Library

## Abstract

Aidon is an autonomous AI agent that takes a single goal in plain language and carries it through research, planning, sandboxed execution, code-based verification, human approval, and live execution. It is written as a self-hosted application: the operator runs the agent, its interfaces, and its memory on their own machine or server, and there is no Aidon-hosted service. The agent was built during a ten-day hackathon and is described by its own documentation as experimental.

The pipeline runs in a fixed order. A goal enters through the WebUI, a conversational command-line chat, WhatsApp, Slack, the v1 API, or MCP. Mode selection chooses Plan mode (the default), Ask mode (a guided interview that ends in a verified specification), an attached spec sheet, or Execute mode. Aidon then recalls past episodes and knowledge from a hybrid memory store and performs source-backed research, admitting a fact only when a fetched excerpt contains it. A planner emits a directed acyclic graph of steps carrying dependencies, deliverables, and acceptance criteria. The graph executes in a sandbox (Modal, Docker, a confined local backend, or a subprocess), is verified by code that reads the produced artifacts, and only failed steps are repaired, at most three attempts. An approval gate presents one decision card before any live action and fails closed on timeout. Live execution runs only approved actions, verifies again, and rolls back on failure. Finally, a learn phase persists the DAG and any new skills so that a similar goal later can adapt a saved workflow instead of re-planning.

Aidon additionally grows its own capabilities: plugins are drafted, sandbox-tested, statically scanned, and adopted only on human approval, and skills move through a candidate → validated → trusted lifecycle, with only trusted skills entering plan prompts.

## 1. Introduction

Many people want to use an AI system to finish a complex task, but not everyone knows how to write the prompt sequence, or how to steer an agent through the intermediate steps, that such a task requires. Aidon's stated answer is to move that burden from the user to the agent: the user states a goal, and the agent figures out the workflow, builds or acquires the capabilities it needs, and validates its own work while spending as little time and as few tokens as it can.

Two properties distinguish this design from a plain tool-using loop. The first is that *completion is decided by code, not by assertion*. Verification is a program that reads the deliverables in the run workdir and evaluates the acceptance criteria attached to each step; a model may be consulted as a second opinion, but the snapshot records that this second opinion is off by default. The second is that *autonomy is bounded by consent*. A gate sits between the sandboxed plan and the live action, every consequential action passes through human review, and the gate fails closed when the human does not answer. Repair is confined to failed steps and to three attempts, so failure does not cascade into an unbounded retry loop.

The paper describes Aidon from a pinned snapshot of the repository at commit `5ecbbdec`: the README, the `src/` layout, and the signatures of 24 flow-critical files. The snapshot contains imports, classes, functions, and module docstrings, but no function bodies and no results. The description below is therefore an architectural one. Where the snapshot names a component without documenting its behavior, we name it and stop.

The contributions we document are:

1. **A single goal-execution pipeline** in which mode selection, interview-to-spec, recall, research, DAG planning, sandboxed execution, code verification, bounded repair, human approval, live execution with rollback, and learning are separate, inspectable stages composed by one runner (`src/agentic/loop.py`).
2. **A DAG-first plan representation** with strict validation, topological ordering, level computation, checkpointed and optionally parallel execution, crash-resume, and a file-based library that supports saving, listing, adapting, and deleting workflows.
3. **A capability-acquisition path with an approval seam**: preflight, static scan for unsafe patterns, human approval, and commit, so that a plugin's tools become usable in the current run and in every later goal.
4. **A hybrid memory framework** with four store adapters, dense plus optional sparse retrieval, retention decay, redaction, and promotion of episodic points into long-term knowledge.
5. **An honest accounting of what the snapshot does and does not establish**, including the fact that it contains evaluation-shaped modules but no reported measurements.

## 2. Related Work

We keep this section general and descriptive. The snapshot cites no literature, so we do not either; the groupings below are categories of approach, not claims about specific papers.

**Prompt-driven tool loops.** The simplest autonomous agent is a chat model with a tool registry, run in a react-style loop: the model proposes a call, the harness executes it, the result returns as text, and the model continues. Aidon's snapshot contains exactly this primitive as `run_react(client, messages, tools)` in the goal loop. What Aidon adds around it is not the loop but the scaffolding: a typed plan, a verifier, an approval gate, and a budget governor.

**Plan-then-execute agents.** A family of systems decomposes a goal into a plan before acting, which makes the plan a reviewable artifact. Aidon's plan is a DAG rather than a flat list, which is what allows it to compute levels for parallel execution, to repair a subset of nodes, and to record what depends on what.

**Retrieval-augmented agents and episodic memory.** Long-running agents commonly persist conversation turns and task episodes and retrieve them by embedding similarity. Aidon's memory layer is a hybrid store (dense vectors plus optional learned