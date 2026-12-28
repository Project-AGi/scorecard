# Aidon: Safe, Verifiable Goal Execution with Human-Approved Autonomous Workflows

## Abstract

Aidon is an experimental autonomous AI agent for safe, verifiable goal execution. It accepts a goal in natural language through a web or command-line interface, WhatsApp, or Slack, and can either plan directly or conduct a guided interview that produces a verified specification. Its reasoning engine, Muse Spark Open through the Baseten API, supports goal understanding, planning, workflow construction, recall, repair, and verification; local and supporting services provide chat, routing, embeddings, speech, and optional media capabilities. Aidon researches and recalls relevant material, represents a plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria, and executes work in a sandbox before live action. Code-based checks verify deliverables, failed steps are repaired with bounded attempts, and a human approval gate controls consequential actions, failing closed on timeout. Approved work is executed and verified, with rollback on failure. Successful workflows and validated skills can be persisted and adapted to later goals, while tool plugins are scanned, sandbox-tested, and adopted only with human approval. The snapshot describes an actively developed hackathon system rather than a benchmarked product; it provides architectural evidence but no measured accuracy, speed, or benchmark results.

## Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this problem by letting users express a goal in plain language while the agent plans, builds needed capabilities, and validates its work.

The snapshot presents four main contributions: natural-language goals and interviews, creation and adoption of tools and skills, human review of consequential actions, and directed acyclic graph workflows that can be saved and adapted after successful runs. Aidon was built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and remains under active development.

## Related Work

Autonomous agents commonly combine language models with planning, tools, memory, and human oversight. Aidon relates to these approaches through its goal-driven loop, but emphasizes sandbox-first execution, code-based verification, explicit approval gates, and reusable DAG workflows. The snapshot does not provide a comparative evaluation against other agent systems, so these are architectural distinctions rather than claims of measured superiority.

## Method / Architecture

### Goal-execution pipeline

1. **Goal intake and mode selection.** A user supplies a goal in chat, on WhatsApp or Slack, or on the command line. Plan mode is the default. Ask mode conducts a guided interview whose answers become a verified specification; an attached spec sheet can also supply requirements. Execute mode can run directly through the workflow.

2. **Research and recall.** When used, Aidon performs web search and YouTube research and recalls past episodes and knowledge through hybrid memory retrieval. The README states that facts are included only when a source excerpt contains them. The research interfaces represent sources and research reports rather than treating unsupported model assertions as sourced facts.

3. **DAG planning.** The reasoning model constructs steps, deliverables, and acceptance criteria as a directed acyclic graph, including dependencies, rather than as a loose list. The DAG code supports validation, topological ordering, modification, composition, and adaptation.

4. **Sandbox execution and verification.** Work runs in Modal Sandbox, Docker, subprocess, or on a VM over SSH; the README also identifies Bubblewrap as a local execution option. Deliverables are verified by code. An optional model second opinion exists but is off by default. Only failed steps are repaired, with at most three attempts.

5. **Human approval.** A decision card is required before live action, and consequential actions pass through human review and approval. The approval card fails closed on timeout. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.

6. **Live execution and rollback.** Aidon executes only what was approved, verifies the result, and rolls back on failure.

7. **Learning and reuse.** Eligible successful workflows are saved as DAGs and can be recalled and adapted to similar goals. New skills are persisted, allowing later goals to reuse and adapt prior work rather than repeat all planning.

The README also documents capability growth around this loop. A tool plugin is a directory containing a manifest and module files. It is drafted, tested in the sandbox, scanned for unsafe patterns, and adopted only after human approval; its tools then become usable in the current run and later goals. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

At the code-structure level, `src/system/main.py` provides the command-line entry point, while `runtime.py` contains construction helpers for configuration, memory, sandboxes, approval gates, governors, and researchers. `model_client.py` defines a common model-client interface with HTTP, native, Meta API, and fake clients. `agentic/loop.py` defines `GoalRunner`, described as coordinating plan, sandbox execution, verification, approval, and learning. Separate modules cover interviews, specifications, research, planning, DAGs, execution, adaptation, storage, verification, and learning. Memory, sandbox, tool, plugin, and approval code is grouped under `src/memory/`, `src/capabilities/`, and `src/interface/`. Because the snapshot contains signatures without bodies, it does not establish additional internal control flow beyond the documented run order.

The README identifies Muse Spark Open as the main agentic reasoning model. It also describes local Ollama serving Llama 3.2 for front-end chat, Clef 9B for routing and ranking, EmbeddingGemma 2 for embeddings, optional Muse Image 1.0 and Muse Voice Transcribe capabilities, Fish Audio for speech output, and SQLite, FAISS, or Qdrant memory backends.

## Evaluation

The snapshot supports a description of capabilities, not an empirical benchmark evaluation. Aidon can accept natural-language goals, conduct interviews, produce verified specifications, research and recall information, construct DAG plans, execute in sandboxes, verify deliverables, obtain human approval, perform live execution with rollback, and persist successful workflows and skills. It also supports tool and skill adoption through a documented approval lifecycle and optional voice, image, messaging, and other integrations.

No benchmark numbers, accuracy figures, latency measurements, or speed claims are supplied. In particular, the README’s statement that workflow reuse can reduce repeated planning work, tokens, and calls is a design intention, not a reported measurement. The source signatures demonstrate the presence of components but do not demonstrate their runtime performance.

## Limitations

Aidon is experimental and under active development; the README explicitly says that not all planned agentic capabilities are implemented. Several future items are not built, including procedural generation of arbitrary 3D game assets, a dedicated live toolset subsystem, a stronger Tier-2 sandbox backend spike, deterministic plan validation with a canonical plan format and cross-file validator, and an exploratory Biological Simulation Layer with a fruit-fly connectome.

The optional model verifier is off by default, and repair is limited to failed steps with at most three attempts. External integrations require their own configuration or credentials. Aidon has no central Aidon-hosted service: it must be run on the owner’s computer or server. Remote Modal execution sends the configured sandbox workdir to Modal, and integrations such as Fish Audio, Gmail, and Slack send the data required for those features to their providers.

## Conclusion

Aidon’s contribution is a goal-driven agent architecture that combines natural-language interaction, DAG planning, sandbox execution, code-based verification, human approval, and reusable workflows. The pinned snapshot establishes these components and their intended flow, while leaving empirical performance and several planned capabilities unresolved.

## References

1. **Aidon repository**, OppaAI/Aidon, pinned snapshot commit `5ecbbdec`, snapshot date 2026-11-04.
2. **Aidon README**, supplied in the pinned snapshot; describes capabilities, quickstart, models, supporting stack, layout, and future work.
3. **Aidon source tree**, supplied in the pinned snapshot; lists the `src/` layout.
4. **Aidon core structure snapshot**, supplied in the pinned snapshot; contains imports, class names, and function signatures without function bodies.
5. The README’s guide index references `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`; these documents are referenced by the snapshot rather than independently evaluated here.