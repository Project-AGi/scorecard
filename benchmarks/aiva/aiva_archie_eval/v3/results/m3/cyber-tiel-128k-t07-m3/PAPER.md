# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent that takes a user's goal in natural language and carries it to completion through a sandboxed, code-verified, and human-governed pipeline. Built during a ten-day hackathon, Aidon lets a person describe a goal through a chat interface, a messaging platform (WhatsApp or Slack), or the command line; the agent then researches the goal, plans a workflow as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria, executes work inside an isolated sandbox, verifies results with code, and — before any consequential live action — presents a single human approval card that fails closed on timeout. Its design rests on four ideas: (1) natural language and an optional guided interview as the source of a verified goal specification; (2) self-created and human-approved tools and skills that grow the agent's capabilities; (3) a strict human-in-the-loop decision gate so autonomy never outruns consent; and (4) DAG-based planning plus memory so past workflows are recalled and adapted to new goals rather than blindly replayed. Execution runs in sandboxes (Modal, Docker, Bubblewrap, subprocess, or SSH), results are verified by code with an optional, default-off model second opinion, only failed steps are repaired (at most three attempts), and successful plans and adopted skills are persisted for reuse. Memory is a hybrid SQLite + FAISS or Qdrant store using EmbeddingGemma 2 embeddings. The whole system runs on the user's own machine with no central Aidon-hosted service. This paper describes the architecture, the goal-execution pipeline, and the safety and learning mechanisms, and discusses what the current snapshot can and cannot do.

## 1. Introduction

Many people want to use artificial intelligence to accomplish complex tasks but do not know how to write effective prompts or guide a model through the required steps. Aidon addresses this gap by letting a user express a goal in plain language and letting the agent plan, build the capabilities it needs, and validate its own work. The system's promise, stated in its own documentation, is to let AI figure out the workflow to complete a user's goal while using as little time and tokens as possible.

The design is built around safety and verifiability rather than raw autonomy. Every consequential action is reviewed by a human before it goes live; nothing unproven runs in the live environment. Work runs in a sandbox first, is verified by code, and only failed steps are repaired, up to a fixed number of attempts. The agent's autonomy is therefore bounded by its owner's consent.

Aidon's contributions can be summarized as follows:

- **Natural-language and interview-driven goals.** Users give a goal in plain language; an optional guided interview (Ask mode) turns a conversation into a verified specification, or an attached spec sheet can supply requirements directly.
- **DAG planning with explicit deliverables.** Plans are represented as directed acyclic graphs whose steps carry dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step.
- **Sandboxed, code-verified execution.** Work runs in an isolated sandbox and is checked by code, with an optional model second opinion that is off by default, and limited repair of only failed steps.
- **Human-in-the-loop decision gating.** A single approval card stands before any live action and fails closed on timeout, so the agent never acts without consent.
- **Self-growing capabilities.** Tools and skills can be drafted, sandbox-tested, scanned for unsafe patterns, and adopted only on human approval; skills follow a candidate to validated to trusted lifecycle.
- **Memory and adaptation.** Successful workflows and new skills are persisted and can be recalled and adapted to similar goals, reducing repeated planning over time.

## 2. Related Work

Aidon sits within several broad areas of autonomous-agent research, though the current snapshot does not cite specific prior works. The most relevant general directions are tool-using or agentic language models that plan and call external functions; sandboxed code execution used to run and check generated code; retrieval-augmented memory that stores and recalls past episodes and knowledge; workflow planning that represents tasks as graphs of dependent steps; human-in-the-loop control that gates autonomous actions behind approval; and skill acquisition, in which agents extend their own capabilities. It also relates to systems that keep a decision-maker in the loop by failing closed rather than proceeding on timeout. Aidon combines these ideas into a single pipeline that starts from a natural-language goal and ends with a verified, human-approved result. The exact placement relative to other systems remains an open characterization, since the project is experimental and under active development.

## 3. Method and Architecture

The pipeline runs from the user's goal to completion. Its orchestrator, `GoalRunner` (`src/agentic/loop.py`), ties together a model client, a sandbox, a memory store, an approval gate, a plugin registry, and a budget governor. The following steps describe the flow in order.

### 3.1. Entry, configuration, and the model interface

The system starts from `src/system/main.py`, which builds a command-line parser and launches either the WebUI or a conversational command-line chat. Configuration is loaded from the environment and a local `.env` file through `Config` (`src/system/config.py`), which defines the Aidon home, working directory, and library directory. Runtime construction is shared between the command line and service startup in `src/system/runtime.py`.

All model access goes through a single model-client interface (`src/system/model_client.py`), behind which any model can be placed. Concrete implementations include `HttpModelClient`, `NativeModelClient`, and `MetaModelAPIClient`, alongside a `FakeClient` used for testing. In the deployed setup the reasoning engine is Muse Spark Open (served through Baseten), but the interface is model-agnostic. Supporting models include Muse Image 1.0 for image generation and editing, Muse Voice Transcribe for speech-to-text, and Llama 3.2 served locally through Ollama for the front-end chat experience.

### 3.2. Goal intake and mode selection

The user provides a goal in plain language. The agent then selects a mode. Plan mode is the default and runs straight through. Ask mode runs a guided interview that turns chat answers into a verified specification. An attached spec sheet can also supply requirements, or the goal can run directly through an Execute mode. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

### 3.3. Interview to a verified specification

In Ask mode, `InterviewRunner` (`src/agentic/interview.py`) conducts a chat-based interview to fill in missing details. It can start from a message through `start_from_message`, or load an attached spec sheet through `load_attached_spec`. The result is a `Spec` (`src/agentic/spec.py`) — a structured specification with a Markdown sheet and placeholder budget parsing — which is checked with `Spec.verify`. Only a verified spec drives planning, and an attached sheet can bypass the interview entirely.

### 3.4. Research and recall

Before planning, the agent gathers external facts and past context. The `Researcher` (`src/agentic/research.py`) fetches allowed URLs and answers a question against a set of claimed facts, returning a `ResearchReport` with `Source` entries — facts are used only when a source excerpt actually contains them. Alongside this, hybrid recall is performed over past episodes and stored knowledge through `Memory.recall` and `Memory.recall_both` (`src/memory/memory.py`). Embeddings are produced by EmbeddingGemma 2, and memory is stored in a hybrid SQLite + FAISS or Qdrant store (`src/memory/stores.py`), with keyword vectors used as a fallback.

### 3.5. Planning as a directed acyclic graph

Planning is handled by `PlanningMixin` (`src/agentic/planning.py`), which builds a plan from the goal, failure context, verified spec, research context, and available skills, and can replan after research through `_research_and_replan`. The plan is a DAG (`src/agentic/dag.py`) of `DAGNode` entries, each carrying arguments, a deliverable, and dependencies. The DAG exposes `add`, `remove`, `modify`, `reorder`, `topological_order`, and `validate`/`validate_strict`, and can be serialized to plan steps. When a similar past workflow exists, the agent can adapt it rather than rebuild from scratch, through `adapt_dag`, `compose_dags`, and `combine_dags` (`src/agentic/dag.py`) together with the adaptation logic in `src/agentic/adapt.py`. Only trusted skills enter the plan prompt, following the skill lifecycle.

### 3.6. Sandbox execution and code verification

Execution runs inside a `Sandbox` (`src/capabilities/sandbox.py`) — an isolated working directory with resource limits, supporting Bubblewrap, Docker, subprocess, or SSH backends, and Modal for remote execution. The only tools the loop executes directly come from a `ToolRegistry` (`src/capabilities/tools.py`). Plan-wide validation, repair, and execution are coordinated by `PlanRunMixin` (`src/agentic/plan_run.py`), and steps run through `DAGExecutor` (`src/agentic/dag_executor.py`), which records crash-resume checkpoints and can resume from partial results.

Verification is by code, not by assertion. The verifier (`src/agentic/verify.py`) reads deliverables, computes ledger totals, and checks criteria such as budget currency and requested content. An optional model verifier (`src/agentic/verifier_model.py`) can give a second opinion but is off by default. Only failed steps are repaired, at most a fixed number of attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS` in `src/agentic/run_types.py`).

### 3.7. Human approval before live action

Before any consequential live action, the agent presents a single decision card. The `ApprovalGate` (`src/interface/approval.py`) asks a question and returns a `Decision`, with a policy that fails closed on timeout. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. Nothing unproven goes live.

### 3.8. Live execution and rollback

Only the approved actions are executed live. Live runs are verified again, and on failure the system rolls back. This keeps the live environment limited to actions the owner has explicitly consented to.

### 3.9. Learning and persistence

After a run, the agent learns. DAGs are persisted through `DagStore` (`src/agentic/dag_store.py`), which saves and lists workflows for later recall and adaptation. New tools and skills are adopted through `PluginRegistry.adopt` (`src/capabilities/plugins.py`) after being drafted, sandbox-tested, and scanned for unsafe patterns, and skills progress through the `LifecycleStore` (`src/capabilities/skill_lifecycle.py`) candidate to validated to trusted lifecycle. An idle `run_learn_cycle` (`src/agentic/learn_cycle.py`) performs self-improvement over the skill library. All of this is bounded by a file-based `Governor` (`src/agentic/governor.py`) that enforces caps on calls, tokens, and learns and fails closed.

## 4. Evaluation

The following describes what the current snapshot can do. It is derived only from the README, the source tree, and the file signatures provided; no benchmark numbers, accuracy figures, or speed claims are reported here, and the README itself states that the project is experimental, built during a ten-day hackathon, and not fully implemented. Based on the snapshot, Aidon can:

- Accept a goal in natural language across the WebUI, WhatsApp, Slack, or the command line.
- Interview the user to produce a verified specification, or accept an attached spec sheet, or run straight through in a plan or execute mode.
- Research a goal using web search and YouTube, returning facts tied to source excerpts, and combine this with hybrid recall over past episodes and knowledge.
- Plan a workflow as a DAG whose steps carry dependencies, deliverables, and acceptance criteria, and adapt past workflows to new goals.
- Execute work in a sandbox (Modal, Docker, Bubblewrap, subprocess, or SSH) and verify results by code, with an optional, default-off model second opinion.
- Repair only failed steps, at most a fixed number of attempts.
- Gate consequential live actions behind a single human approval card that fails closed on timeout.
- Execute only approved actions live, verify them, and roll back on failure.
- Persist DAGs and adopt new tools and skills, so future similar goals can reuse and adapt past work.
- Recall and adapt past workflows via a hybrid SQLite + FAISS or Qdrant memory store with EmbeddingGemma 2 embeddings.
- Enforce budget and capability caps through a file-based, fail-closed governor.

What the snapshot does not provide: no reported benchmark results, no accuracy or success-rate figures, no speed or token-cost measurements, and no claim that planned agentic capabilities are all implemented. The only demonstration artifact described is a standalone intro deck, with a demo video noted as coming soon. Memory-backend selection, integrations (search, email, messaging), and remote execution each require their own local configuration or credentials when used.

## 5. Limitations

The limitations below are grounded in the snapshot rather than inferred:

- **Experimental and partially implemented.** The entire codebase was written during a ten-day hackathon (October 26 – November 4, 2026), and the README states that not all planned agentic capabilities are implemented yet.
- **Planned features not in the repository.** The roadmap lists ideas that are not in the code, including procedural 3D game-asset generation, a dedicated live toolset, a stronger sandbox backend, deterministic plan validation, and a biological simulation layer.
- **Verification relies on the human gate by default.** The optional model verifier is off by default, so the human approval card is the primary safety gate rather than automated verification.
- **Limited repair budget.** Only failed steps are repaired, and only a fixed number of times, which bounds how far the agent can self-correct.
- **Approval fails closed on timeout.** This is a safety property, but it also means a timeout blocks progress rather than proceeding autonomously.
- **Self-created capabilities require approval.** Tools and skills must be sandbox-tested, scanned, and human-approved before they are usable, which constrains fully autonomous capability growth.
- **Single-user, no central service.** Aidon has no central Aidon-hosted service: the app and WebUI run on the user's own machine or server, and selected integrations send the data they need to their providers.
- **Configuration-dependent.** Memory backend selection, remote sandbox, and integrations such as search, email, and messaging require local configuration or credentials when used.
- **No public evaluation artifacts.** The README points to a demo deck and a "coming soon" video rather than published results, so external evaluation is not yet available.

## 6. Conclusion

Aidon is an experimental autonomous agent that turns a natural-language goal into a verified, human-approved result. It interviews or accepts a spec, researches the goal, plans it as a DAG of steps with deliverables and criteria, executes inside an isolated sandbox, verifies by code, and gates live action behind a single fail-closed approval card. It grows its own tools and skills under human approval, enforces caps through a fail-closed governor, and persists and adapts past workflows through hybrid memory. Built during a ten-day hackathon, it is under active development; the snapshot demonstrates the architecture and pipeline but reports no benchmark results, and several planned capabilities remain unimplemented.

## References

- **Aidon README.** The project's primary documentation, describing its purpose, the four hackathon capabilities, the model and infrastructure stack, the `src/` layout, the quickstart, the guides, and the post-hackathon roadmap. `github.com/OppaAI/Aidon` (commit 5ecbbdec, 2026-11-04).
- **Aidon source tree (TREE).** The `src/` layout grouped into `system`, `memory`, `agentic`, `interface`, `capabilities`, and `social`, together with the `docker/` directory and `compose.yaml`, showing no top-level modules under `src/` beyond the group packages.
- **Aidon core structure snapshot (STRUCTURE).** The signatures (imports, classes, and methods, without bodies) of 24 flow-critical files across `system`, `agentic`, `memory`, `capabilities`, and `interface`, used here to describe the goal-execution pipeline.
- **Aidon repository.** The full codebase at `github.com/OppaAI/Aidon`, licensed Apache-2.0, built for the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), and marked experimental.