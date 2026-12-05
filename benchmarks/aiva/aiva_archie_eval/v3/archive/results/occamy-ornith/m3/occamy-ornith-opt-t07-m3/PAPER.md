# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution with Adaptive Workflows

## Abstract

Aidon is an autonomous AI agent that takes a goal expressed in plain natural language and executes it end to end: understanding the intent, interviewing the user to fill gaps, researching facts with sources, planning the work as a directed acyclic graph, building the tools it needs, sandboxing and verifying its own code, routing every consequential action through human approval, and persisting successful workflows for future reuse. It is built around four demonstrated capabilities: natural-language and interview-driven goal intake, self-expansion of capabilities through tested and human-approved tool and skill plugins, a fail-closed human-in-the-loop approval gate that precedes all live action, and DAG-based workflow generation that is stored and adapted across similar goals. The agent's reasoning engine is the Muse Spark Open model, supported by optional Meta models for images and speech-to-text, a local Llama 3.2 front end, a Clef 9B routing model, and a hybrid memory layer of SQLite with FAISS and Qdrant. Aidon runs in a sandbox (Modal, Docker, Bubblewrap, or an SSH VM) so that unproven work never goes live. This paper describes the system's architecture and goal-execution pipeline as realized in the open-source snapshot (commit 5ecbbdec, 2026-11-04), drawn only from the README, source tree, and component signatures available there.

## 1. Introduction

Many people want to use AI to accomplish complex, multi-step tasks, but bridging that intent and execution usually requires the user to write careful prompts, decompose the problem themselves, and guide each step. Aidon addresses this by letting a user state a goal in ordinary language and letting the agent plan, expand its own capabilities, test its work, and carry it out while keeping the human in control of consequential decisions.

The core contributions, as evidenced in the snapshot, are:

- **A full goal-execution pipeline** from natural-language goal (or guided interview) through research, DAG planning, sandboxed execution with code-based verification, human approval, live execution with rollback, and post-run learning.
- **Self-created capabilities.** Tools and skills are drafted, sandbox-tested, scanned for unsafe patterns, and adopted only after human approval, so the agent can grow niche capabilities tailored to a user's task.
- **A fail-closed human decision gate.** Every consequential action passes through a single approval card before it goes live, with verification by code, repair of only failed steps (bounded at three attempts), and rollback on failure.
- **Adaptive DAG workflows.** Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Successful workflows are persisted and adapted to future similar goals rather than regenerated from scratch.
- **Multi-channel intake.** The same conversation works in a WebUI, on WhatsApp or Slack, or on the command line.

Aidon is deliberately not a hosted service: the app and memory run on the owner's own machine, and only the data required by a chosen integration (for example a sandbox provider or a TTS service) leaves that machine.

## 2. Related Work

Aidon sits in the broad space of autonomous agentic systems that decompose high-level goals into executable steps. It shares the general shape of earlier "plan-execute-verify" agent designs: plan the work, execute it in a controlled environment, and check the result against acceptance criteria. Where it diverges from many prototype agents is in how deliberately it constrains autonomy at each stage — sandboxing first, code-based verification rather than model assertion, a hard human approval gate before any live action, and a bounded repair loop.

Its self-expansion of capabilities relates to work on extensible tool-use agents and plugin ecosystems, but Aidon adds a staged adoption lifecycle (candidate, validated, trusted) with sandbox testing and security scanning before a tool is ever exposed to a live run. The use of a directed acyclic graph to represent dependencies, deliverables, and acceptance criteria distinguishes its planning from unstructured tool-call lists.

Aidon also combines several threads that are often separate: retrieval-augmented memory that distinguishes facts-only recall by source excerpt, an adaptive DAG that generalizes past workflows by goal shape rather than replaying them, and a governor that enforces file-based caps on calls, tokens, and learn cycles with fail-closed semantics. The agent is positioned as a personal, owner-hosted assistant rather than a deployed service, which shapes many of its trade-offs.

## 3. Method / Architecture

This section traces the goal-execution flow in order, from the user's goal to completion, as realized in the snapshot.

### 3.1 Intake and Mode Selection

The user supplies a goal through one of three intake surfaces: the WebUI, a messaging channel (WhatsApp or Slack), or the command line. The system routes the conversational front end through a local Ollama instance serving Llama 3.2, which handles lightweight chat turns so that the more expensive reasoning model is reserved for agentic work.

Aidon then chooses a mode:

- **Plan mode (default).** The agent proceeds directly to understanding and planning the goal.
- **Ask mode.** A guided interview converts chat answers into a verified specification before any planning. An attached spec sheet can also supply the requirements directly.
- **Execute mode.** A supplied specification can be run straight through.

The interview component (`interview.py`) drives a structured conversation with a bounded number of questions, records the exchange, and produces a `Spec` object (`spec.py`) that carries budget and requirement fields. The spec is verified against a schema before planning proceeds, and it can be persisted to disk.

### 3.2 Research with Source-Bound Facts

Before planning, Aidon can research the goal. The researcher (`research.py`) performs web search and YouTube retrieval and returns a `ResearchReport` composed of `Source` objects. A defining constraint is that recalled knowledge contributes facts only when a source excerpt contains them; the system does not treat model assertion as evidence. The researcher carries an allowlist and grant configuration that bounds which sources and domains are reachable.

### 3.3 Planning as a Directed Acyclic Graph

Planning (`planning.py`) produces a `Plan` represented as a `DAG` (`dag.py`). Each node (`DAGNode`) carries a task, a deliverable, dependencies (`depends_on`), and acceptance criteria. The DAG structure — rather than a loose step list — is what lets the agent reason about what depends on what and what "done" means per step. The plan is validated (`dag.validate` / `dag.validate_strict`) for acyclicity and structural consistency before execution.

If research returns material that changes the plan, or if earlier attempts failed, the agent replans. A failure-lessons note (`_failure_lessons_note`) and stored failure patterns inform the replan rather than repeating the same mistake.

### 3.4 Capability Triage and Self-Creation

Before or during execution, the agent assesses whether existing tools and skills suffice (`capability_triage.py`, `capability_interview.py`). When a capability is missing, Aidon can create it. The capability-creation flow (`goal_tool_creation.py`, `plugin_generation.py`) drafts a tool as a plugin directory containing a manifest and module files. That draft is:

1. **Tested in the sandbox first** (`sandbox.py`), so unproven code never runs in the live environment.
2. **Scanned for unsafe patterns** (`plugin_scan.py`, `security_gate.py`, `security_rules/`), including checks for forbidden patterns and size limits.
3. **Adopted only on human approval** (`plugins.py`, `plugin_acceptance.py`).

Adopted tools become usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle (`skill_lifecycle.py`, `skill_library.py`, `skill_import.py`), and only trusted skills enter plan prompts. A governor (`governor.py`) bounds how often learning and adoption occur, and the acquisition path is governed (`acquisition_governor.py`, `mcp_acquisition.py`) to keep self-expansion within safe limits.

### 3.5 Sandbox Execution with Code-Based Verification

Execution runs inside a `Sandbox` (`sandbox.py`) — an isolated working directory with resource limits (memory, CPU, file size, CPU seconds) and an isolation backend. Supported backends, in order of deployment, are Modal Sandbox, Docker, a local subprocess, and an SSH VM the owner already operates; Bubblewrap is the default isolation mechanism for local execution.

The loop executes only the tools the sandbox is allowed to call directly (`tools.py`), verifying each deliverable against the DAG's acceptance criteria (`verify.py`). Verification is evidence-based: it inspects actual output artifacts (for example extracting text from PDFs or office files, checking ledger totals, parsing currency) rather than accepting the model's own report. An optional model second opinion (`verifier_model.py`) exists but is off by default.

Only failed steps are repaired, and repairs are bounded (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS` in `run_types.py`), so the agent does not loop indefinitely. A crash-resume `DAGExecutor` (`dag_executor.py`) checkpoints each node so a run can resume from the last completed step.

### 3.6 Human Approval Gate

Before any live action, the agent presents a single decision card through an `ApprovalGate` (`interface/approval.py`). The gate asks the user to approve or reject, and it **fails closed on timeout** — an unanswered card is treated as a reject. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. Nothing unproven goes live: work is sandboxed and verified first, and the approval card gates the transition from sandbox to live execution.

### 3.7 Live Execution, Verification, and Rollback

Once approval is granted, the agent executes the approved steps in the live environment. Each live action is re-verified against its acceptance criteria. If verification fails, the agent rolls back the failed work. This keeps the agent's autonomy from outrunning the owner's consent: the only actions that reach the live environment are those that were planned, sandbox-tested, verified, and explicitly approved.

### 3.8 Learning and Workflow Persistence

After a successful run, the DAG and any newly created skills are persisted. The `DagStore` (`dag_store.py`) records completed workflows, and `adapt.py` generalizes a past experience to a new goal by matching goal shape and adapting nodes and tools rather than replaying the workflow blindly. `dag_from_experience` and `adapt_experience` together let the agent recall and reuse prior workflows for similar goals, reducing repeated planning over time. An idle `learn_cycle` (`learn_cycle.py`) periodically consolidates the skill library, retiring or refining skills. Memory (`memory.py`, `stores.py`) stores episodic and semantic records with hybrid dense/sparse retrieval, retention decay, and redaction of sensitive content.

### 3.9 Models and Infrastructure

The reasoning engine is Muse Spark Open, served through the Baseten API, handling goal understanding, interviewing, plan and DAG construction, workflow recall and adaptation, step repair, and verification. Supporting models and services:

- **Muse Image 1.0** — image generation/editing as an optional, approval-gated, credit-aware tool, invoked only when a workflow requires an image.
- **Muse Voice Transcribe** — speech-to-text, letting users speak to the agent.
- **Llama 3.2** (local Ollama) — the front-end chat experience.
- **Clef 9B** (Modal-served) — compact routing and ranking decisions, including intent routing and workflow selection.
- **EmbeddingGemma 2** (local via Sentence Transformers/PyTorch) — dense embeddings for memory and RAG.
- **SAM** — segmentation, used for video editing.
- **Fish Audio** — text-to-speech output.

Memory backends are configurable: SQLite with FAISS is preferred, with Qdrant as an optional store and plain SQLite as a fallback. Web search can use Tavily or SearXNG; YouTube, Gmail, and Slack are integrated through their respective APIs.

## 4. Evaluation

This section describes what Aidon can do, grounded only in the capabilities and components present in the snapshot. The snapshot does not include benchmark suites, accuracy measurements, or performance timings, so no such figures are reported here.

**Capabilities demonstrated in the snapshot:**

- **Natural-language goal intake** across a WebUI, WhatsApp, Slack, and the command line, with Plan mode as the default and Ask mode providing a guided interview that yields a verified spec.
- **Research with sources**, returning structured `Source`/`ResearchReport` objects and constraining recalled facts to those supported by a source excerpt.
- **DAG planning** with dependencies, deliverables, and acceptance criteria, including replanning driven by research or failure lessons.
- **Sandboxed execution** with resource limits across four backend families (Modal, Docker, subprocess, SSH VM) and Bubblewrap isolation, plus code-based verification of deliverables.
- **Human approval gating** that fails closed on timeout and accepts approval from messaging channels.
- **Live execution with rollback** on verification failure, with repair bounded to failed steps and a limited number of attempts.
- **Self-created capabilities** via a tested-scanned-approved plugin and skill lifecycle.
- **Workflow persistence and adaptation**, storing successful DAGs and generalizing them to new goals.

**What the snapshot confirms structurally but does not measure:** the memory system's hybrid retrieval, the adaptive DAG's generalization quality, and the governor's caps are all implemented and present in the codebase, but the snapshot provides no quantitative evaluation of recall quality, adaptation success rate, token/cost savings, or runtime. These are left for future evaluation work and are not claimed here.

## 5. Limitations

Several limitations are grounded in the snapshot itself:

- **Early-stage implementation.** The README and roadmap explicitly state that Aidon was built during a ten-day hackathon and remains under active development; not all planned agentic capabilities are implemented. The system should be treated as experimental.
- **No deterministic plan validation.** Plan, ledger, and deliverable consistency is not yet enforced by a canonical cross-file validator before approval; the approval gate and code verification are the primary controls today.
- **Limited live toolset.** Individual live tools exist (for example YouTube and webcam), but a dedicated, distinct live-toolset subsystem separate from sandbox tools is not yet implemented.
- **Incomplete procedural 3D asset generation.** Primitive shapes (cube, sphere, cylinder) exist, but generating arbitrary game assets such as a crate, chair, or sword does not yet yield a usable mesh.
- **Sandbox backend is evolving.** A Tier-2 backend behind the isolation seam is planned as a spike; Bubblewrap remains the default pending further probing.
- **Model second opinion is off by default**, and the optional verifier model adds cost without a demonstrated accuracy benefit; the default verification path relies on code-based evidence.
- **No central service, by design.** This is a feature rather than a limitation, but it means remote features (Model API, Modal, Fish Audio, Gmail, Slack) require the owner's own configuration and credentials, and data for those features is sent to the respective providers.

## 6. Conclusion

Aidon is an owner-hosted autonomous agent that turns a plain-language goal into a completed, verified outcome: it interviews or receives the goal, researches with source-bound facts, plans as an adaptive DAG, builds the tools it needs through a tested-and-approved lifecycle, executes in a sandbox under a fail-closed human approval gate, and persists successful workflows for reuse. Its design emphasis is on keeping autonomy bounded at every stage — sandbox first, code-based verification, human consent before live action, and bounded repair — while still allowing the agent to expand its own capabilities and adapt past work. The open snapshot (commit 5ecbbdec, 2026-11-04) documents a functional but early system, with several planned capabilities still under construction.

## References

1. **Aidon README** — the project's top-level documentation, describing its purpose, the four hackathon capabilities, models, stack, quickstart, and roadmap. Repository: OppaAI/Aidon (https://github.com/OppaAI/Aidon), commit 5ecbbdec, 2026-11-04.
2. **Aidon source tree** (`src/` layout) — the directory structure grouping code into `system`, `memory`, `agentic`, `interface`, `capabilities`, and `social` modules, as listed in the project's TREE.
3. **Aidon core structure** (v1 signature snapshot) — the signatures, classes, and methods of the 24 flow-critical files used in this paper, provided in the pinned snapshot.
4. **Aidon documentation** (`docs/`) — the FEATURES, INSTALLATION, CONFIGURATION, USAGE, SECURITY, ARCHITECTURE, and ROADMAP guides referenced for capability and architecture detail.
5. **Aidon repository** (OppaAI/Aidon, Apache-2.0 licensed) — the full codebase underlying the snapshot.