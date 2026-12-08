# Aidon: Safe, Verifiable Goal Execution for Autonomous Agents

## Abstract

Aidon is an autonomous AI agent built for the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) that takes a single natural-language goal — given in chat, on WhatsApp or Slack, or on the command line — and drives it to completion. It plans the work as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria; executes the plan in a sandbox (Modal Sandbox, Docker, subprocess, or a VM over SSH); verifies results by code rather than by assertion; routes every consequential action through a human approval gate that fails closed on timeout; and learns from successful runs by persisting the DAG and new skills so that similar future goals reuse and adapt prior work. Aidon is designed for people without programming or AI experience: it can interview the user to fill in missing details, draft and sandbox-test its own tools and skills, and keep a human in the loop for every consequential decision. This paper describes Aidon's architecture and goal-execution pipeline as captured in a pinned snapshot of the codebase (commit 5ecbbdec, 2026-11-04), and is deliberately honest about what the snapshot does and does not show.

## Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this gap by letting the agent itself figure out the workflow needed to complete a user's goal, while using as little time and tokens as possible. The user expresses a goal in plain language; Aidon chooses a mode (Plan mode by default, Ask mode for a guided interview that produces a verified spec, or Execute mode for straight-through runs), researches and recalls relevant past work, constructs a DAG plan, executes it in a sandbox, verifies the result by code, pauses for human approval before any live action, and persists what it learned. The result is an agent whose autonomy never outruns its owner's consent: nothing unproven goes live.

The four capabilities highlighted by the project are: (1) human natural language and interview as source input, (2) growth of its own capabilities through tool/skill creation, (3) a human in the loop for decisions, and (4) DAG graph generation of workflows after successful runs.

## Related Work

Aidon sits in the family of autonomous agent systems that turn a high-level goal into a sequence of actions. Its distinguishing features, as described in the snapshot, are not a single algorithm but a set of design choices: planning as a DAG rather than a loose list, verification by code rather than by model assertion, a fail-closed human approval gate, sandboxed execution with repair of only failed steps (at most 3 attempts), and reuse of past workflows by adapting them to new goals rather than replaying them blindly. Against this backdrop, Aidon's approach is best understood as an engineering composition of planning, execution, verification, approval, and learning components, rather than a novel learning algorithm. The snapshot does not provide comparative benchmarks against other agent systems, so no quantitative claims are made here.

## Method / Architecture

Aidon's code lives in `src/`, grouped into six modules: `system/` (config, model client, `main.py` entry point), `memory/` (SQLite+FAISS and Qdrant stores, EmbeddingGemma embeddings, application records, entity graph, KB, experience, redaction), `agentic/` (goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research), `interface/` (WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control), `capabilities/` (sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video), and `social/` (one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts).

### The goal-execution pipeline

1. **Intake and mode selection.** The user gives a goal in plain language via chat, WhatsApp, Slack, or the command line (`python -m src.system.main goal "..."`, or `./launch.sh goal "..."`). Plan mode is the default. Ask mode runs a guided interview (`InterviewRunner` in `agentic/interview.py`) that turns chat answers into a verified spec (`Spec` in `agentic/spec.py`); an attached spec sheet can also provide the requirements; Execute mode runs straight through. The interview produces a spec sheet that is verified before planning.

2. **Research and recall.** Aidon performs real research — facts with sources, not model assertions — via `Researcher` (`agentic/research.py`), which fetches URLs and reports claims with sources. It also recalls over past episodes and knowledge via hybrid search (dense + sparse) in the memory framework, with facts taken only if a source excerpt contains them.

3. **Planning.** The planner (`PlanningMixin` in `agentic/planning.py`, plus `planner.py`, `planning.py`, `prompts.py`, `triage`, and `critic`) constructs steps, deliverables, and acceptance criteria as a DAG (`agentic/dag.py`), not a loose list. The DAG is validated (`validate`, `validate_strict`, `topological_order`), and eligible successful workflows are saved (`DagStore` in `agentic/dag_store.py`) so they can be recalled and adapted to similar goals (`agentic/adapt.py`, `memory/experience.py`).

4. **Sandbox execution.** The plan runs in a sandbox (`capabilities/sandbox.py`): Modal Sandbox, Docker, subprocess, or a VM over SSH. Execution is coordinated by `DAGExecutor` (`agentic/dag_executor.py`), which supports crash-resume checkpoints, partial results, and parallel workers (`execute_parallel`). Tool calls go through `ToolRegistry` (`capabilities/tools.py`), the only tools the loop executes directly. Failed steps are repaired, at most 3 attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`), and only failed steps are repaired.

5. **Verification.** Results are verified by code, not by assertion: `verify.py` extracts text from deliverables (PDF, office, binary), checks criteria (budget currency, shopping items, exact content), and verifies the plan (`verify_plan`). An optional model second opinion exists but is off by default.

6. **Approval.** Before any live action, the agent passes through a human approval gate (`interface/approval.py`, `ApprovalGate`). The gate fails closed on timeout. Approvals can also be given by replying "approve" or "reject" on WhatsApp or Slack.

7. **Live execution.** Only what was approved goes live; the agent verifies and rolls back on failure.

8. **Learn.** Successful runs persist the DAG and new skills (`agentic/learn_cycle.py`, `capabilities/skill_lifecycle.py`), so the next similar goal reuses and adapts prior work, reducing repeated planning work over time. Skills follow a candidate → validated → trusted lifecycle; only trusted skills enter plan prompts.

### Supporting components

- **Model client** (`system/model_client.py`): one interface, any model behind it — `HttpModelClient`, `NativeModelClient` (Ollama), `MetaModelAPIClient`, and `FakeClient` for testing.
- **Memory** (`memory/memory.py`, `memory/stores.py`): SQLite+FAISS preferred with Qdrant fallback (`make_store`), EmbeddingGemma 2 for dense embeddings (`memory/embedder.py`), optional FastEmbed/SPLADE sparse retrieval, with keyword vectors when sparse is not enabled. `SQLiteFaissStore` and `QdrantStore` implement hybrid ranking (`retention_rank`, `_rrf`).
- **Plugins and skills** (`capabilities/plugins.py`, `plugin_scan.py`, `skill_lifecycle.py`): a tool plugin is a directory with a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal.
- **Governor and budgets** (`agentic/governor.py`, `budgets.py`): file-based caps (max calls, tokens, learns), fail closed.
- **Interface** (`interface/`): WebUI, messaging (WhatsApp, Slack), v1 API, MCP, triggers, scheduler, approval, run control.
- **Social** (`social/`): one-way publishing to Threads and Instagram, plus YouTube search, metadata, and transcripts.

### Models and services

- **Main agentic model:** Muse Spark Open (Baseten API) — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier.
- **Images:** Muse Image 1.0 (generation approval-gated and credit-aware), via the same API key and endpoint as the chat model.
- **Speech-to-text:** Muse Voice Transcribe, via a transcribe tool.
- **Front-end chat:** Llama 3.2 served through local Ollama.
- **Decision model:** Clef 9B (Modal) for compact routing and ranking decisions.
- **Segmentation:** SAM, via the Meta Model API Responses API.
- **Speech output:** Fish Audio (text-to-speech).
- **Embedding model:** Google EmbeddingGemma 2 (`google/embeddinggemma-2`), loaded locally through Sentence Transformers and PyTorch.
- **Sandbox and inference hosting:** Modal (remote sandbox and Clef inference); local execution also supports Bubblewrap and Docker; SSH can target a VM the owner operates.

## Evaluation

The snapshot provides no benchmark numbers, accuracy figures, or speed claims. The project is experimental and under active development (built during the hackathon, not all planned agentic capabilities implemented yet). What the snapshot does show is the architecture and the design intent: a plan-as-DAG workflow, sandboxed execution with crash-resume checkpoints, code-based verification with optional model second opinion (off by default), fail-closed approval gating, repair of only failed steps (at most 3 attempts), and DAG/skill persistence for reuse. The demo video is listed as coming soon. No quantitative evaluation is reported in the snapshot, and none is invented here.

## Limitations

- The implementation is under active development; not all planned agentic capabilities are implemented yet (the README and roadmap state this explicitly).
- The snapshot gives no measurements: no accuracy, latency, token-savings, or success-rate figures are reported.
- The plan-validation pipeline is not yet fully deterministic: the roadmap lists "deterministic plan validation" (canonical plan format plus cross-file validator) as a future item.
- Procedural 3D game-asset generation is incomplete: cube, sphere, and cylinder primitives exist, but an arbitrary crate, chair, or sword gets no usable mesh yet.
- A dedicated live toolset (distinct from sandbox tools) does not yet exist; individual live tools (YouTube, webcam) exist.
- A stronger sandbox backend (Tier-2 behind the isolation seam) is a spike; bubblewrap remains default until probes say otherwise.
- The biological simulation layer with fruit fly connectome is a long-term open research question, not an implemented capability.
- Aidon has no central Aidon-hosted service; the app and WebUI run on the owner's own computer or server, and integrations (Fish Audio, Gmail, Slack) send data to their providers.

## Conclusion

Aidon is an autonomous agent that takes a plain-language goal and drives it to completion through a structured pipeline: mode selection and optional interview, research and recall, DAG planning, sandboxed execution, code-based verification, fail-closed human approval, live execution with rollback, and learning for reuse. Its contribution is architectural rather than algorithmic: a composition of planning, execution, verification, approval, and learning components designed for non-technical users, with the human kept in the loop for every consequential decision. The snapshot shows a working, experimental system under active development, with no quantitative benchmarks reported.

## References

- Aidon README (pinned snapshot, commit 5ecbbdec, 2026-11-04): project description, four hackathon capabilities, model stack, quickstart, layout, and roadmap.
- Aidon source tree (`src/`, commit 5ecbbdec): `system/`, `memory/`, `agentic/`, `interface/`, `capabilities/`, `social/` module layout.
- Aidon core structure snapshot (v1, signatures only): `main.py`, `model_client.py`, `config.py`, `runtime.py`, `loop.py`, `interview.py`, `spec.py`, `research.py`, `planning.py`, `dag.py`, `adapt.py`, `dag_executor.py`, `plan_run.py`, `verify.py`, `dag_store.py`, `learn_cycle.py`, `governor.py`, `memory.py`, `stores.py`, `sandbox.py`, `tools.py`, `plugins.py`, `skill_lifecycle.py`, `approval.py`.
- Aidon repository: OppaAI/Aidon (GitHub), Apache-2.0, experimental status, Meta Global AI Developer Hackathon (October 26 – November 4, 2026).