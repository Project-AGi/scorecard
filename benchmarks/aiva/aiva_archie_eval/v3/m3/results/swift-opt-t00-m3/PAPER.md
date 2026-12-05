# Aidon: Safe, Verifiable Goal Execution with Human-Approved DAG Workflows

## Abstract

Aidon is an experimental autonomous AI agent for safe, verifiable goal execution. It accepts a user's goal in natural language through chat, WhatsApp, Slack, or a command-line interface, and converts that goal into a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria. Before any consequential live action, Aidon runs work in a sandbox, verifies results by code, repairs failed steps with bounded attempts, and asks a human for approval through a fail-closed decision card. If approved, it executes only the approved actions, verifies them, and rolls back on failure. Aidon combines a model client abstraction, a memory system with hybrid dense/sparse retrieval, a research component that records sourced facts, a plugin/skill system that can draft, sandbox-test, scan, and adopt new capabilities under human approval, and a DAG store that persists successful workflows for later recall and adaptation. The system is designed to keep autonomy bounded by human consent, code-based verification, and resource governance. This paper describes Aidon's architecture and goal-execution pipeline from the pinned snapshot, and states its capabilities and limitations without inventing benchmark results.

## Introduction

Many users want AI systems to accomplish complex tasks, but they may not know how to write effective prompts, decompose a goal into steps, or verify that the resulting work is correct. Aidon addresses this gap by letting a user state a goal in plain language while the agent handles the intermediate workflow: understanding the goal, asking for missing details when needed, researching relevant facts, planning a structured workflow, testing the work in a sandbox, obtaining human approval before live action, and learning from successful runs.

Aidon's central contribution is a goal-execution pipeline that treats a plan as a DAG rather than a loose list of instructions. Each step can have dependencies, deliverables, and acceptance criteria. The pipeline is explicitly safety-oriented: sandboxed execution, code-based verification, bounded repair attempts, human approval, and rollback are part of the normal flow rather than optional add-ons.

The snapshot also shows a capability-growth design. Aidon can draft, test, scan, and adopt tools and skills as plugins. Skills follow a lifecycle in which only trusted skills enter plan prompts. Successful workflows are stored as DAGs and can later be recalled and adapted to similar goals. Together, these components make Aidon a study in bounded autonomy: the agent can plan and act, but consequential actions remain subject to human review and verifiable evidence.

## Related Work

Aidon relates to several broad families of autonomous-agent systems.

First, it resembles LLM-based agents that combine natural-language understanding, planning, tool use, and memory. Aidon's distinguishing emphasis is that the plan is represented as a DAG with explicit dependencies, deliverables, and acceptance criteria, and that execution is separated into sandboxed testing, approval, and live action.

Second, Aidon is related to work on tool-augmented agents and plugin systems. Its plugin model is conservative: a plugin is a directory with a manifest and module files, is tested in a sandbox, scanned for unsafe patterns, and adopted only after human approval. Skills additionally move through a candidate, validated, and trusted lifecycle.

Third, Aidon connects to memory-augmented agents and retrieval-augmented generation. It uses embeddings, dense and sparse retrieval, episodic and knowledge collections, and retention-based pruning. The snapshot describes hybrid retrieval over stored episodes and knowledge, with facts constrained to source excerpts during research.

Fourth, Aidon is related to human-in-the-loop agent systems. Its approval gate is fail-closed on timeout, and approvals can be given through chat surfaces such as WhatsApp or Slack. This places human consent directly in the execution path before live actions.

Finally, Aidon is related to sandboxed execution systems for code and commands. It supports isolated workdirs, resource limits, and multiple execution backends, including local subprocess-style execution, Docker, Modal, and SSH-targeted VM execution as described in the snapshot.

## Method / Architecture

Aidon is organized around a goal-execution pipeline. The pinned snapshot shows the main entry point in `src/system/main.py`, runtime construction helpers in `src/system/runtime.py`, configuration in `src/system/config.py`, and the goal loop in `src/agentic/loop.py`. The pipeline proceeds from user input to learning as follows.

### 1. Goal Intake and Mode Selection

A user gives Aidon a goal in plain language. The snapshot shows that the same conversation can occur in chat, on WhatsApp or Slack, or on the command line. The entry point constructs a `GoalRunner` with the components needed for the run: a model client, sandbox, approval gate, memory, plugin registry, researcher, governor, trace, run control, and optional execution backends.

Aidon supports different entry modes. Plan mode is the default. Ask mode performs a guided interview that turns chat answers into a verified spec. An attached spec sheet can also provide requirements. Execute mode allows a run to proceed straight through when appropriate.

The interview component is implemented in `src/agentic/interview.py`. `InterviewRunner` can start from a message, prefill a spec, load an attached spec sheet, save a spec, and record exchanges. The spec model in `src/agentic/spec.py` provides `Spec`, `verify`, `spec_sheet`, `spec_sheet_md`, and `parse_spec_sheet`, so the goal can be represented as a structured, verifiable specification before planning.

### 2. Research and Recall

After intake, Aidon can research the goal and recall relevant prior experience. The README describes this stage as web search and YouTube, plus hybrid recall over past episodes and knowledge, with facts admitted only if a source excerpt contains them.

The research component in `src/agentic/research.py` defines `Source`, `ResearchReport`, and `Researcher`. `Researcher`