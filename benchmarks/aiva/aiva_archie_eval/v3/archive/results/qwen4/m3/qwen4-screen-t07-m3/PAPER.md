# Aidon: A Human-Gated, Sandbox-First Agent for Verifiable Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent that accepts a goal in plain natural language and carries it through a fixed, gated pipeline: mode selection, research and memory recall, plan construction as a directed acyclic graph, sandboxed execution, code-based verification, human approval, live execution with rollback, and learning. The user states an outcome rather than a workflow. Plan mode is the default; Ask mode runs a guided interview that produces a verified specification before planning; an attached spec sheet can supply requirements directly; Execute mode runs straight through. Plans are represented as DAG nodes carrying dependencies, deliverables, and acceptance criteria, so that "done" is defined per step and dependencies are explicit. Work is executed in a sandbox with resource limits before anything touches a live surface; deliverables are checked by code that reads the artifacts, with an optional model second opinion that is off by default; only failed steps are repaired, bounded by an attempt cap. Consequential actions pass a human approval gate that fails closed on timeout. Successful workflows can be persisted, recalled, and adapted to similar goals, and tools or skills can be drafted, sandbox-tested, scanned for unsafe patterns, and adopted only on human approval. The snapshot describes architecture and capability only. It contains no benchmark results, accuracy figures, or latency measurements, and this paper reports none.

## 1. Introduction

Many people want to use a language model to accomplish a complex task, but do not know how to decompose that task into a workflow, or how to steer an agent through the steps that decomposition implies. Aidon's stated premise is that the agent should derive its own workflow from a natural-language goal, while spending as little time and as few tokens as it can, and while validating its own work before anything becomes real.

Three problems recur whenever an agent is given that much latitude. First, the *specification* problem: a short goal is underdetermined, so the agent guesses. Second, the *trust* problem: an agent that can act cannot be distinguished from an agent that has acted, so failures are discovered by the user after the fact. Third, the *repetition* problem: without a durable record of what worked, each goal is planned from scratch.

Aidon addresses these with structure rather than with a single stronger model. Underdetermination is handled by an interview and a specification object that is verified before planning. Trust is handled by ordering: sandbox before live, verification by code before approval, approval before any consequential action, rollback on failure. Repetition is handled by persisting successful plans as DAGs and by a skill lifecycle in which only trusted skills enter plan prompts.

The contribution of this paper is a description of that design as it appears in a pinned snapshot of the repository (commit `5ecbbdec`, 2026-11-04), together with an explicit account of what the snapshot does and does not establish. The snapshot is a README, a source tree, and signatures for 24 flow-critical files. It is not an evaluation. Accordingly, the Evaluation section below reports the capabilities that the snapshot documents and states plainly where it offers no measurement.

## 2. Related Work

The snapshot does not cite external systems, and this section therefore stays general rather than attributing anything to specific published work.

Approaches to autonomous language-model agents that are visible in the surrounding landscape fall into a few broad families. *Prompt-driven assistants* produce an answer in one pass and leave decomposition to the user; they are simple and safe by inaction, but they do not complete multi-step tasks. *Tool-calling agent loops* let a model choose actions from a registry and iterate over observations; they are flexible, but the trajectory is emergent, which makes it hard to know in advance what will run or what "done" means. *Plan libraries and workflow templates* fix the workflow in advance; they are predictable, but they do not grow new capabilities or adapt to goals they were not written for. *Retrieval-augmented systems* ground answers in stored or fetched material without necessarily gating any action. *Human-in-the-loop systems* interleave agent proposals with human review, but the placement and enforcement of the gate varies widely.

Aidon is best read as a composition of these families with a strong ordering constraint imposed on top: an interview and a verified spec on the input side, a DAG with per-step acceptance criteria on the planning side, sandboxed execution and code verification on the action side, a fail-closed approval gate before anything live, and persistence plus adaptation on the learning side. Its own code reflects the ReAct-shaped primitive — `src/agentic/loop.py` exposes a `run_react(client, messages, tools)` helper — but the goal pipeline is not a free loop; it is a staged run with bounded repair and a human decision point.

Two honesty caveats. The snapshot contains no comparison against any other agent system, and no experiment in which Aidon is placed against an alternative. And the auxiliary systems named in Aidon's badges and stack (inference hosts, vector stores, search providers) are infrastructure dependencies, not competing agent designs.

## 3. Method and Architecture

This section walks the goal-execution pipeline in order, from the user's goal to completion, following the run order documented in the README and the signatures of the 24 pinned files.

### 3.1 Entry, configuration, and runtime construction

A goal enters through one of several surfaces. `src/system/main.py` exposes `main(argv)`, built on `cli_parser.build_parser`, and can hand off to `cli_webui.run_webui` for the browser interface, which the README documents at `http://127.0.0.1:8765/`. The same conversation is reachable on WhatsApp or Slack through the `interface` group (`messaging.py`, `whatsapp.py`,