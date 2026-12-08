# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent designed to take a single natural-language goal and carry it through planning, sandboxed execution, human approval, and learning. Given a goal in chat, on WhatsApp or Slack, or on the command line, Aidon chooses a mode (Plan by default, Ask for a guided interview that produces a verified spec, or Execute), researches and recalls relevant past work, constructs a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria, executes the plan in an isolated sandbox, verifies results by code, pauses for a human approval card before any live action, and persists the resulting workflow so that similar future goals can reuse and adapt it. Aidon is built for the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is marked experimental. Its reasoning engine is Muse Spark Open (via Baseten), with Muse Image 1.0 for optional image generation, Muse Voice Transcribe for speech-to-text, Llama 3.2 via local Ollama for front-end chat, Clef 9B for compact routing decisions, EmbeddingGemma 2 for dense embeddings, Fish Audio for text-to-speech, and SAM for segmentation. Memory is hybrid (SQLite + FAISS, with Qdrant and in-memory fallbacks), and execution runs in Modal Sandbox, Docker, bubblewrap, subprocess, or a VM over SSH. The snapshot provides no benchmark numbers, accuracy figures, or speed claims; this paper describes the architecture and capabilities as documented in the repository, and explicitly notes where measurements are absent.

## Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this gap by letting the agent itself figure out the workflow for completing a user's goal, while using as little time and tokens as possible. The user expresses a goal in plain language; Aidon plans, builds the capabilities it needs, validates its work, and keeps a human in the loop for every consequential decision.

The four capabilities showcased for the hackathon are:

1. **Human natural-language and interview as source input** — goals in plain language, with an optional guided interview that produces a verified spec before planning; the same conversation works in chat, WhatsApp or Slack, or on the command line.
2. **Grows its own capabilities with tools/skills creation** — drafting, sandbox-testing, and adopting tools and skills that plug into agentic workflows, including niche ones tailored to a user's own task.
3. **Keeps a human in the loop for decision** — every consequential action passes through human review and approval before it goes live, with verification and rollback on failure.
4. **DAG graph generation of workflows after successful runs** — plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, and eligible successful workflows are saved and can be recalled and adapted to similar goals.

## Related Work

Aidon sits in the family of autonomous agent systems that combine a language model with tools, memory, and an execution loop. Related approaches include ReAct-style reasoning-and-acting loops, plan-then-execute agents, and DAG-based workflow planners. Aidon's distinctive choices are: (a) plans represented as DAGs rather than loose lists, with explicit dependencies, deliverables, and acceptance criteria; (b) execution in an isolated sandbox with code-based verification rather than model assertion; (c) a fail-closed human approval gate before live actions; (d) hybrid memory (dense + sparse retrieval) with retention decay; and (e) workflow recall and adaptation across goals, rather than blind replay. Aidon is not a general-purpose framework like a single-shot chatbot; it is a goal-execution pipeline with explicit safety and learning stages. No external benchmark comparisons are claimed in the snapshot.

## Method / Architecture

The pipeline runs from user goal to completion, in the following order.

### 1. Goal input and mode selection

The user supplies a goal in plain language via chat (WebUI), WhatsApp or Slack, or the command line (`python -m src.system.main goal "..."` or `./launch.sh goal "..."`). Aidon chooses a mode:

- **Plan mode** (default): plans and executes directly.
- **Ask mode**: a guided interview turns chat answers into a verified spec (a spec sheet) before planning.
- **Execute mode**: runs straight through.

An attached spec sheet can also provide the requirements. The interview produces a `Spec` (goal, budget, deliverables, criteria, etc.), which is verified before planning.

### 2. Research and recall

Before planning, Aidon performs research: web search and YouTube, plus hybrid recall over past episodes and knowledge. Facts are only used if a source excerpt contains them. Research is cached and allow-listed; the researcher is constructed per conversation context.

### 3. Planning

The planner constructs a plan as a DAG of steps with dependencies, deliverables, and acceptance criteria — not a loose list. The planner can replan after research failures (`_research_and_replan`), and can compose or adapt DAGs from past experiences. Skill context (trusted skills only) is injected into plan prompts.

### 4. Sandbox execution

The plan is executed in an isolated sandbox. Backends include Modal Sandbox, Docker, bubblewrap, subprocess, and a VM over SSH. Resource limits (timeout, memory, CPU, file size) are applied. The DAG executor supports parallel workers and crash-resume checkpoints. Only sandbox tools are executed directly by the loop; plugins and skills are adopted through a separate lifecycle.

### 5. Verification and repair

After execution, results are verified by code (`verify_plan`, `check_criterion`, budget/currency/shopping-item/exact-content criteria), not by model assertion. An optional model second opinion exists but is off by default. Failed steps are repaired at most 3 attempts. Plan-wide validation and repair are coordinated by the plan-run mixin.

### 6. Human approval

Before any live action, a single decision card is presented. The approval gate fails closed on timeout. Approvals can also be given by replying "approve" or "reject" on WhatsApp or Slack. Only approved actions go live.

### 7. Live execution

Approved actions execute live, with verification and rollback on failure.

### 8. Learning

Successful workflows are persisted as DAGs (and new skills), so the next similar goal can recall and adapt the workflow — reducing repeated planning work and token/call usage over time. Skills follow a candidate → validated → trusted lifecycle; only trusted skills enter plan prompts. A learn cycle runs over the skill library (consolidation, auto-retirement, governor checks).

### Supporting components

- **Model client**: one interface (`ModelClient`) with `HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, and `FakeClient`; chat, streaming, and tool-call parsing.
- **Memory**: SQLite + FAISS preferred, Qdrant fallback, in-memory fallback; hybrid dense + sparse ranking; retention decay; entity graph; KB; experience store; redaction.
- **Tools and plugins**: sandbox tools (`ToolRegistry`), plugin system (manifest + module files, sandbox testing, unsafe-pattern scan, human approval, adoption), skill lifecycle (candidate → validated → trusted).
- **Governor**: file-based caps (max calls, tokens, learns), fail closed.
- **Trace and budgets**: run trace, budgets, run control, scheduler, triggers.
- **Interface**: WebUI, messaging (WhatsApp/Slack), v1 API, MCP, scheduler, approval, run control.
- **Social**: one-way social publishing (Threads and Instagram), YouTube search/metadata/transcripts.

## Evaluation

The snapshot provides no benchmark numbers, accuracy figures, or speed claims. Aidon is marked experimental and under active development; not all planned agentic capabilities are implemented yet. The demo video is listed as "coming soon." The honest evaluation statement is: Aidon can take a natural-language goal, interview the user, research and recall, plan as a DAG, execute in a sandbox, verify by code, pause for human approval, and persist the workflow for reuse — as documented in the README and source tree. No quantitative measurements are available in the snapshot.

## Limitations

- Aidon is experimental and under active development; the README explicitly notes that not all planned agentic capabilities are implemented yet.
- The demo video is not yet available ("coming soon").
- Procedural 3D game-asset generation is not complete: cube, sphere, and cylinder primitives exist, but an arbitrary crate, chair, or sword gets no usable mesh yet.
- A dedicated live toolset (distinct from sandbox tools) does not yet exist; individual live tools (YouTube, webcam) exist.
- A Tier-2 sandbox backend behind the isolation seam is a spike; bubblewrap remains default until probes say otherwise.
- Deterministic plan validation (canonical plan format plus cross-file validator) is not yet implemented.
- The biological simulation layer with fruit fly connectome is a future research direction, not implemented.
- No benchmark numbers, accuracy figures, or speed claims are available in the snapshot.
- The demo uses Meta's Model API at runtime; integrations such as Fish Audio, Gmail, or Slack send data to their providers; keys remain in local configuration.

## Conclusion

Aidon is an experimental autonomous agent that takes a single natural-language goal and carries it through mode selection, research and recall, DAG planning, sandboxed execution, code-based verification, human approval, live execution, and learning. Its distinctive choices are DAG-based plans with explicit dependencies and acceptance criteria, fail-closed human approval, hybrid memory with retention decay, and workflow recall/adaptation across goals. The snapshot documents the architecture and capabilities but provides no quantitative evaluation; the system is under active development and not all planned capabilities are implemented.

## References

- Aidon repository (OppaAI/Aidon), pinned snapshot at commit 5ecbbdec, 2026-11-04: README (`README.md`), source tree (`src/`, vendor/static excluded), and core structure (v1 snapshot — signatures, no bodies).
- Aidon documentation: `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md` (referenced in the README).
- Aidon source files (signatures only, no bodies): `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, `src/interface/approval.py`.