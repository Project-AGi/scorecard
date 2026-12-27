# Aidon: Human-Approved, Verifiable Goal Execution with Adaptive DAG Workflows

## Abstract

Aidon is an experimental autonomous AI agent for safe, verifiable goal execution. A user expresses a goal in plain natural language through a command-line interface, chat, WhatsApp, or Slack, with optional speech-to-text support. Aidon can plan directly, conduct a guided interview that produces a verified specification, accept an attached specification sheet, or run in Execute mode. Its goal-execution pipeline combines sourced research and memory recall with directed acyclic graph (DAG) planning, sandboxed execution, code-based verification, bounded repair, and human approval before live actions. Only approved actions proceed live, with verification and rollback on failure. Aidon also supports tool and skill creation through drafting, sandbox testing, security scanning, and human approval. After successful runs, eligible workflows can be persisted as DAGs and adapted to similar later goals. The pinned snapshot describes the architecture and exposes source interfaces, but reports no quantitative benchmark results. Aidon remains under active development, and several planned capabilities are explicitly not yet implemented.

## Introduction

Many users want AI to accomplish complex tasks but lack the prompting skill or knowledge needed to specify the required workflow. Aidon addresses this gap by allowing a goal to be expressed conversationally while the agent plans, builds necessary capabilities, and validates its work.

The snapshot highlights four contributions: natural-language goals and interviews; sandbox-tested tool and skill adoption; human review of consequential actions; and reusable DAG workflows learned after successful runs. Its design emphasizes that autonomy remains bounded by human consent and that deliverables are checked against explicit criteria rather than accepted solely on a model’s assertion.

## Related Work

General autonomous-agent approaches commonly combine language-model reasoning, planning, tools, memory, and execution environments. Aidon belongs to this design space, while making human specifications, approval gates, code-based verification, and DAG-based workflows explicit parts of its loop. It also supports local execution and storage alongside optional remote services, rather than requiring a central Aidon-hosted service.

This snapshot does not provide a comparative study or external paper citations, so the relationship to other approaches is descriptive rather than an empirical comparison.

## Method / Architecture

The goal-execution flow proceeds as follows:

1. **Goal intake and mode selection.** The user supplies a goal in natural language through chat, WhatsApp, Slack, or the command line. Plan mode is the default. Ask mode conducts a guided interview whose answers become a verified specification; an attached specification sheet can supply the requirements instead. Execute mode can run directly.

2. **Research and recall.** Aidon can use web search and YouTube research alongside hybrid recall over previous episodes and stored knowledge. The research interface represents sourced reports and URL claims; the README states that facts are used only when a source excerpt contains them. Memory interfaces support SQLite, SQLite with FAISS, or Qdrant, with configurable backend selection.

3. **DAG planning.** The planner constructs steps with dependencies, deliverables, and acceptance criteria. The DAG representation supports validation, topological ordering, modification, composition, and adaptation rather than relying on a loose list of steps. Only trusted skills enter plan prompts.

4. **Sandbox execution.** Work is executed in an isolated sandbox or workdir. The README lists Modal Sandbox, Docker, subprocess, and an SSH-connected VM as execution options; Bubblewrap and Docker are also described for local execution. The sandbox interface includes execution backends and resource-limit controls.

5. **Verification and bounded repair.** Deliverables and criteria are checked by code. An optional model second opinion is available but is off by default. Only failed steps are repaired, with at most three attempts. The snapshot also defines DAG-execution interfaces for checkpoints, parallel execution, and crash resume.

6. **Human approval.** A decision card is presented before any live action. The approval gate fails closed on timeout, and approvals can also be supplied by replying `approve` or `reject` on WhatsApp or Slack.

7. **Live execution.** Only approved actions are executed live. Results are verified, and failure triggers rollback.

8. **Learning and capability growth.** Eligible successful workflows are saved as DAGs and can later be recalled and adapted to similar goals. New skills follow a candidate → validated → trusted lifecycle. A tool plugin is a directory containing a manifest and module files; it is sandbox-tested, scanned for unsafe patterns, and adopted only after human approval. Its tools then become available in the current and later runs.

The source layout separates system configuration and model clients, agentic planning and execution, memory, capabilities and plugins, and interface and approval concerns. The README names Muse Spark Open as the main reasoning model, Llama 3.2 through local Ollama for front-end chat, Clef 9B for routing decisions, and EmbeddingGemma 2 for embeddings. Optional integrations include Muse Image 1.0, Muse Voice Transcribe, and Fish Audio text-to-speech.

## Evaluation

The snapshot is an implementation and documentation snapshot, not a benchmark report. It supplies no comparative measurements, accuracy figures, latency results, throughput figures, or benchmark scores, so no quantitative performance claim is made.

The capabilities described by the snapshot are:

- Natural-language goal intake, guided interviews, specification sheets, and multiple modes of operation.
- Sourced web and YouTube research combined with episodic and knowledge recall.
- DAG construction with dependencies, deliverables, and acceptance criteria.
- Sandboxed execution, code-based verification, bounded repair, human approval, live verification, and rollback.
- Human-approved tool and skill adoption with testing, scanning, and lifecycle states.
- Persistence, recall, and adaptation of successful DAG workflows.
- Optional image generation, speech transcription, browser automation, messaging, and other configured integrations.

The README itself states that Aidon is under active development and that components continue to be tested. Consequently, the snapshot does not establish measured completion rates, safety guarantees, cost savings, or robustness across execution backends.

## Limitations

- Aidon was built during a ten-day hackathon and remains under active development; not all planned agentic capabilities are implemented.
- Procedural 3D game-asset generation is incomplete. Cube, sphere, and cylinder primitives exist, but an arbitrary requested mesh such as a crate, chair, or sword has no usable mesh yet.
- A dedicated live toolset subsystem does not yet exist, although individual live tools such as YouTube and webcam support are present.
- A stronger Tier-2 sandbox backend remains a spike; Bubblewrap remains the default until probes justify a change.
- Deterministic plan validation is still future work: a canonical plan format and cross-file validator are needed so plan, ledger, and deliverables must agree by code before approval.
- A Biological Simulation Layer involving a fruit-fly connectome is listed as a research direction, not as an implemented capability.
- Execution and integrations can involve external providers, including Modal, Fish Audio, Gmail, and Slack; the README describes the corresponding data sent to those providers and the need for local configuration or credentials.

## Conclusion

Aidon’s contribution is a goal-execution architecture that combines natural-language specification, sourced research, DAG planning, sandbox verification, human approval, and reusable learned workflows. Its snapshot demonstrates a concrete software design and extensive supporting interfaces, while its evaluation status and unfinished capabilities remain explicitly experimental.

## References

1. OppaAI/Aidon repository, pinned snapshot commit `5ecbbdec` (2026-11-04), https://github.com/OppaAI/Aidon.
2. Aidon README supplied in the pinned snapshot, including its capability descriptions, quickstart, model stack, layout, and future-work sections.
3. Aidon source tree (“TREE”) supplied with the snapshot, describing the `src/` module layout.
4. Aidon core structure (“STRUCTURE”) supplied with the snapshot, containing class and function signatures without implementation bodies.