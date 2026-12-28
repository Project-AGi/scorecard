# Aidon: A Human-Approved, Sandbox-Verified Agent for Natural-Language Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent for safe, verifiable execution of goals expressed in natural language. It accepts goals through chat, WhatsApp, Slack, or a command-line interface, and can interview users to turn incomplete requirements into a verified specification. Its goal loop selects a mode, researches and recalls relevant information, constructs a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria, and executes work in a sandbox. Code-based verification, repair of failed steps, human approval before live actions, and rollback on failure are intended to keep autonomy within owner consent. Aidon also supports sandboxed tool and skill creation, with unsafe-pattern scanning and human adoption, and persists eligible successful workflows for later recall and adaptation. The snapshot describes Python implementations for goal looping, planning, DAG execution, memory, verification, approval, plugins, and interface layers, with configurable model, memory, and sandbox backends. No quantitative benchmark results are supplied; the paper therefore treats the snapshot as evidence of architecture and intended capabilities, not measured performance.

## Introduction

Many users want AI to complete complex tasks without having to write effective prompts or manually specify every workflow step. Aidon addresses this problem by letting a user state a goal in plain language while the agent plans, creates needed capabilities, executes work, and validates results.

Its contribution is a goal-execution pipeline that combines natural-language intake, research and memory recall, DAG-based planning, sandboxed execution, code-based verification, human approval, live execution, rollback, and workflow learning. The README presents Aidon as an experimental project built during the Meta Global AI Developer Hackathon and emphasizes that not all planned capabilities are implemented. The source snapshot supports a description of its architecture and intended behavior, but not a claim of mature or quantitatively evaluated performance.

## Related Work

Autonomous agents commonly combine language models with planning, tools, memory, and execution environments. Aidon follows this general agentic pattern while emphasizing human consent, sandbox-first execution, verification, and reuse of successful workflows. Its related-work position is architectural rather than a literature review: the snapshot does not provide a comparison with named external systems or a benchmark, so no superiority claim is made.

## Method / Architecture

The snapshot describes the following goal-to-completion pipeline:

1. **Goal intake and mode selection.** A user supplies a goal in chat, on WhatsApp or Slack, or through the command line. Plan mode is the default. Ask mode conducts a guided interview that produces a verified specification before planning; an attached spec sheet can supply requirements, and Execute mode can run directly. Optional speech-to-text allows spoken input.
2. **Research and recall.** Aidon can use web search and YouTube research, together with hybrid recall over past episodes and knowledge. The research module represents sources and research reports, and the README states that facts are included only when a source excerpt contains them.
3. **DAG construction.** The planner produces steps with dependencies, deliverables, and acceptance criteria rather than a loose list. The DAG module provides validation, topological ordering, adaptation, composition, and conversion to plan steps. Research and failure context can trigger replanning, and only trusted skills enter plan prompts.
4. **Tool and skill acquisition, when needed.** A proposed tool plugin is a directory containing a manifest and module files. It is drafted, tested in the sandbox, scanned for unsafe patterns, and adopted only after human approval. Adopted tools become available in the current and later goals. Skills follow a candidate → validated → trusted lifecycle.
5. **Sandbox execution and verification.** Work runs through a configurable sandbox backend, including Modal Sandbox, Docker, subprocess, or an SSH-targeted VM; the supporting stack also mentions Bubblewrap for local execution. Code checks deliverables and acceptance criteria. An optional model second opinion exists but is off by default. Only failed steps are repaired, with at most three attempts.
6. **Human approval.** A decision card is presented before any live action. Consequential actions require human review and approval, and the approval card fails closed on timeout. Approvals can also be supplied by replying `approve` or `reject` on WhatsApp or Slack.
7. **Live execution and rollback.** Only approved work goes live. It is executed, verified, and rolled back on failure, so the agent’s autonomy does not outrun the owner’s consent.
8. **Learning and reuse.** Eligible successful workflows are persisted as DAGs, and new skills are retained. A later similar goal can recall and adapt the saved workflow rather than replay it blindly. The README presents reduced repeated planning, tokens, and calls as intended benefits, not measured results.

Supporting code separates configuration, model clients, runtime construction, goal looping, memory, execution, plugins, and interfaces. `model_client.py` exposes a common model interface with HTTP, native, Meta API, and fake clients; `runtime.py` constructs the goal runner and its dependencies. Memory supports SQLite, SQLite+FAISS, and Qdrant backends, while a file-based Governor provides call, token, and learning caps with fail-closed checks.

## Evaluation

The pinned snapshot contains **no quantitative evaluation**: it provides no benchmark dataset, accuracy figures, latency measurements, or comparative results. The filenames `benchmark.py` and `eval.py` do not themselves supply measurements. Accordingly, the supported assessment is limited to the capabilities and design claims visible in the README and signatures:

- Aidon can accept natural-language goals through several interfaces and can interview users or parse an attached specification.
- It can research external sources, recall prior experience and knowledge, and construct dependency-aware plans.
- It can execute work in sandboxes, verify deliverables by code, repair failed steps, require approval before live actions, and roll back failures.
- It can acquire tools and skills through sandbox testing, scanning, lifecycle states, and human adoption.
- It can store and adapt successful DAG workflows and support hybrid memory retrieval.
- Optional, configuration-dependent features include image generation and editing, speech transcription, segmentation, browser automation, messaging, and other listed integrations.

The README’s statements about saving tokens and calls and reducing repeated planning are therefore treated as design intentions, not demonstrated performance measurements.

## Limitations

Aidon is explicitly experimental and under active development. The README states that not all planned agentic capabilities are implemented, and the absence of reported measurements prevents conclusions about reliability, accuracy, or speed.

Several future items remain incomplete. Procedural generation of arbitrary 3D game assets is not yet available: cube, sphere, and cylinder primitives exist, but a requested crate, chair, or sword has no usable mesh yet. Individual live tools exist, but a dedicated live toolset subsystem distinct from sandbox tools does not. A stronger Tier-2 sandbox backend remains a spike, with Bubblewrap staying the default pending probes. Deterministic plan validation is also future work; the proposed canonical plan format and cross-file validator would require plan, ledger, and deliverables to agree by code before approval. The Biological Simulation Layer with a fruit-fly connectome is a long-term research idea rather than an implemented capability.

The system also depends on external models, services, credentials, and execution backends. It has no central Aidon-hosted service: the application and WebUI run on the owner’s computer or server. Selecting Modal sends the configured sandbox workdir to Modal, while integrations such as Fish Audio, Gmail, and Slack send the data required by those features to their providers.

## Conclusion

Aidon contributes an experimental, natural-language goal-execution architecture centered on DAG planning, sandbox verification, human approval, rollback, capability creation, and workflow reuse. The snapshot establishes its intended flow and source organization, while leaving quantitative performance and several planned capabilities unestablished.

## References

1. OppaAI/Aidon repository, pinned commit `5ecbbdec`, README snapshot dated 2026-11-04. https://github.com/OppaAI/Aidon  
2. Aidon source tree (“TREE”), `src/` layout with vendor/static excluded, included in the pinned snapshot.  
3. Aidon core structure (“STRUCTURE”), v1 snapshot of imports, classes, and function signatures without bodies, included in the pinned snapshot.  
4. Documentation index named in the README: `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`.