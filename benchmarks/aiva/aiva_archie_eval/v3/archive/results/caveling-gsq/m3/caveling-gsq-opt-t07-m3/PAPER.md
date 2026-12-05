# Aidon: Autonomous AI Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) that takes a single natural-language goal — given in chat, on WhatsApp or Slack, or on the command line — and executes it with a human in the loop. The agent turns a goal into a verified specification (in Ask mode) or runs straight through (Execute mode), researches it, constructs a directed acyclic graph (DAG) of steps with deliverables and acceptance criteria, executes the plan in an isolated sandbox (Modal, Docker, subprocess, or SSH-VM), verifies the result by code (with an optional model second opinion, off by default), routes every consequential action through a human approval gate that fails closed on timeout, executes only what was approved, and persists the successful workflow for reuse and adaptation on later similar goals. Meta models power the agentic reasoning (Muse Spark Open), optional image generation (Muse Image 1.0), and speech-to-text (Muse Voice Transcribe), with Llama 3.2 for front-end chat, Clef 9B for compact routing/ranking decisions, EmbeddingGemma 2 for embeddings, and Fish Audio for speech output. Memory is hybrid (SQLite + FAISS, with optional Qdrant), and skills follow a candidate → validated → trusted lifecycle. The snapshot provides no measured benchmark numbers; Aidon is experimental and not all planned capabilities are implemented.

## Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this gap by letting the agent itself figure out the workflow needed to complete a user's goal, while using as little time and tokens as possible. Users express goals in plain language; Aidon plans, builds the capabilities it needs, and validates its work. The project showcases four capabilities: (1) human natural language and interview as source input, with Plan mode as the default and Ask mode producing a verified spec before planning; (2) growth of its own capabilities through tool/skill creation — drafting, sandbox-testing, and adopting tools and skills that plug into the agentic workflow; (3) a human in the loop for decisions — every consequential action passes human review and approval before going live, with verification and rollback on failure; (4) DAG graph generation of workflows after successful runs, so the agent knows what depends on what and what "done" means for each step, and eligible successful workflows can be recalled and adapted to similar goals.

## Related Work

Aidon sits in the broader class of goal-directed autonomous agents that decompose a high-level objective into an ordered plan, execute it with tool access, and verify the result. Compared with single-prompt assistants, it emphasizes structured planning (a DAG rather than a loose list), sandboxed execution with code-based verification, and explicit human approval gates. Compared with general workflow automation, it emphasizes adaptive reuse: saved workflows are adapted to new goals rather than replayed blindly. Aidon is distinct from other systems not mentioned here (e.g., AuRoRA, CNC, TIC, HRM), which are separate projects, not part of Aidon. The snapshot provides no comparative benchmark numbers, so no quantitative claims are made.

## Method / Architecture

Aidon is organized as a goal-execution pipeline. The run order, from the user's goal to completion, is:

1. **Intake and mode selection.** The user gives a goal in plain language (chat, WhatsApp, Slack, or CLI). Plan mode is the default; Ask mode runs a guided interview that turns chat answers into a verified spec (parseable via `parse_spec_sheet` / `Spec.verify`); an attached spec sheet can provide requirements; or Execute mode runs straight through. The interview produces a Spec with a spec sheet; spec verification gates planning.

2. **Research and recall.** Web search and YouTube are used, plus hybrid recall over past episodes and knowledge (SQLite + FAISS preferred, Qdrant optional). Facts are kept only when a source excerpt contains them (`Researcher.research`, `ResearchReport`, `Source`).

3. **Plan.** The agent constructs steps, deliverables, and acceptance criteria as a DAG (`DAG`, `DAGNode`), not a loose list. Plan construction can replan after research (`_research_and_replan`). The DAG supports validation, topological ordering, and conversion to plan steps (`to_plan_steps`, `topological_order`).

4. **Sandbox.** The plan executes in an isolated workdir — Modal Sandbox, Docker, subprocess, or a VM over SSH — with resource limits (`Sandbox`, `SandboxResult`). Tools are dispatched through `ToolRegistry`; plugin tools are adopted only after sandbox-testing and scan (`Preflight`, `PluginRegistry.adopt`), with unsafe patterns blocked and human approval required.

5. **Verify.** Results are verified by code (`verify_plan`, `check_criterion`, budget/currency/shopping-item/exact-content criteria). An optional model second opinion exists but is off by default. Failed steps are repaired at most 3 attempts (`MAX_ATTEMPTS`), and plan repairs at most `MAX_PLAN_REPAIRS`.

6. **Approve (human).** One decision card before any live action (`ApprovalGate`, `Decision`), fail-closed on timeout. Approvals can be given by replying approve/reject on WhatsApp or Slack. Nothing unproven goes live.

7. **Live.** Only approved actions execute; verification and rollback occur on failure.

8. **Learn.** The successful DAG is persisted (`DagStore.learn`, `Memory`/`experience`), and new skills follow a candidate → validated → trusted lifecycle; only trusted skills enter plan prompts. A learn cycle (`run_learn_cycle`) consolidates the skill library. Later similar goals recall and adapt the workflow (`adapt_experience`, `adapt_dag`, `compose_dags`, `combine_dags`), reducing repeated planning work.

Supporting components: a model client abstraction (`ModelClient`, `HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, `FakeClient`), a model router/Clef client for compact routing and ranking, budgets and governance (`Governor`, `budgets.py`, `context_policy`), trace and metrics, and interface surfaces (WebUI, messaging, v1 API, MCP, triggers, scheduler).

## Evaluation

The snapshot gives no measured benchmark numbers, accuracy figures, or speed claims. Aidon is marked experimental. What the snapshot shows is that the agent can: understand plain-language goals and interview the user to fill missing details; produce verified specs; research with source-backed facts; plan as a DAG with deliverables and criteria; execute in a sandbox; verify by code; route consequential actions through human approval; persist workflows and skills; and recall/adapt them for similar goals. No quantitative results are reported in the snapshot, so no claims beyond these capabilities are made.

## Limitations

- Aidon is experimental and under active development; not all planned capabilities are implemented yet.
- The snapshot reports no benchmarks, accuracy figures, or speed claims.
- The future roadmap lists items not yet built: procedural 3D game-asset generation (only cube/sphere/cylinder primitives exist), a dedicated live toolset (only individual live tools exist), a Tier-2 sandbox backend behind the isolation seam (spike), deterministic plan validation (canonical plan format plus cross-file validator), and a biological simulation layer with the fruit fly connectome (exploration).
- Images are generated/edited only when a workflow requires one; segmentation (SAM) is for video editing; speech-to-text is transcribe-only.
- Memory is local (SQLite + FAISS, or Qdrant); no central Aidon-hosted service.
- The approval gate fails closed on timeout; consequential actions require human approval.

## Conclusion

Aidon contributes an autonomous, human-in-the-loop goal-execution agent that turns a natural-language goal into a verified spec, a DAG plan, sandboxed execution, code-based verification, human approval, and persistent, adaptive workflows — with Meta models powering reasoning, optional image and transcription, and supporting infrastructure for memory, sandbox, and interfaces. It is experimental; the snapshot provides architecture and capabilities, not measured performance.

## References

- Aidon README (pinned snapshot, commit 5ecbbdec, 2026-11-04): goal-execution pipeline, four hackathon capabilities, models and supporting stack, layout, roadmap.
- Aidon source tree (`src/`): `agentic/` (goal loop, DAG, adapt, plan execution/run, verify, dag executor, planner, interview, research, learn cycle, governor), `capabilities/` (sandbox, tools, plugins, skill lifecycle, search, voice, video, etc.), `interface/` (approval, WebUI, messaging, v1 API, MCP, triggers, scheduler), `memory/` (SQLite+FAISS/Qdrant stores, embedder, entity graph, experience, KB, redaction), `social/` (Threads/Instagram, YouTube), `system/` (config, model client, runtime, main).
- Aidon core structure snapshot: signatures of `main.py`, `model_client.py`, `config.py`, `runtime.py`, `loop.py`, `interview.py`, `spec.py`, `research.py`, `planning.py`, `dag.py`, `adapt.py`, `dag_executor.py`, `plan_run.py`, `verify.py`, `dag_store.py`, `learn_cycle.py`, `governor.py`, `memory.py`, `stores.py`, `sandbox.py`, `tools.py`, `plugins.py`, `skill_lifecycle.py`, `approval.py`.
- Aidon repository: OppaAI/Aidon (Apache-2.0, Python 3.12+, Ubuntu 22.04, experimental).