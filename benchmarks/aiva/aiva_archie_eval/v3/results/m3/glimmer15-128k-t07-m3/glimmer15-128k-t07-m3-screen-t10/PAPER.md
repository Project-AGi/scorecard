# Aidon: A Human-in-the-Loop Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent built during the Meta Global AI Developer Hackathon of 26 October to 4 November 2026, and presented in the pinned snapshot at commit `5ecbbdec` as experimental software. It takes a goal stated in plain natural language through a web interface, messaging surfaces, or the command line, and turns that goal into a planned, sandboxed, verified, and human-approved sequence of actions. Its default Plan mode, optional Ask mode interview, and Execute mode produce or use a verified specification before planning. Aidon then combines web and YouTube research with hybrid recall over past episodes and knowledge, constructs a plan as a directed acyclic graph (DAG) of steps with deliverables and acceptance criteria, executes the plan in a sandbox such as Modal, Docker, Bubblewrap, or a local subprocess, verifies deliverables by code, repairs only failed steps, and asks a human to approve a decision card before any live action. Successful workflows can be saved, recalled, and adapted to similar goals. The snapshot supplies the architecture and flow-critical components, but it supplies no benchmark measurements, accuracy figures, or speed claims; Aidon is therefore described here as a working system design demonstrated in its snapshot, not as a system with established quantitative superiority.

## 1. Introduction

Many people who want to use AI to accomplish complex tasks do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses that gap by letting a user state a goal in natural language and by making the agent responsible for planning the workflow, building or reusing the capabilities it needs, executing that workflow first in a sandbox, verifying the result, and keeping a human decision before anything goes live.

The snapshot presents Aidon as an autonomous AI agent for safe, verifiable goal execution. Its stated contributions are fourfold:

1. **Natural-language and interview input.** Goals are understood in plain language, and Ask mode can interview the user to fill in missing details, producing a verified specification before planning. The same conversation is intended to work in chat, on WhatsApp or Slack, or on the command line.
2. **Capability growth.** Aidon drafts, sandbox-tests, scans, and adopts tools and skills that plug into its agentic workflows, including niche tools tailored to a user's task. Adoption is gated by human approval.
3. **Human decision before live action.** Consequential actions pass through human review and approval. Work runs first in a sandbox, is verified by code, and only failed steps are repaired. The approval card fails closed on timeout.
4. **Workflow reuse after successful runs.** Plans are represented as DAGs with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.

The snapshot describes Aidon as still under active development and notes that not all planned agentic capabilities are implemented yet. The paper below therefore describes the architecture present in the snapshot, not a completed or quantitatively evaluated product.

## 2. Related Work

Autonomous agents commonly combine a language model, a planning loop, tool use, and some form of memory. Aidon belongs to this general family: a model client supplies reasoning, a goal loop plans and executes steps, tools act on files and external services, and memory stores episodes and knowledge for later recall.

Aidon differs in emphasis rather than by claiming a new general theory of agency. Its distinctive design choices, as described in the snapshot, are the explicit DAG representation of a plan, code-based verification of deliverables, sandbox-first execution, fail-closed human approval before live action, and a lifecycle in which tools, skills, and successful DAGs are tested and adopted before reuse. These choices align with the broader practice of keeping humans in control of consequential actions and of treating agent outputs as claims to be checked rather than as proof of completion.

No specific prior systems, papers, authors, or citations are claimed in the snapshot for this comparison. The related-work discussion is therefore kept general and descriptive: Aidon is presented as one implementation of the pattern "plan, act in an isolated environment, verify, approve, then act live," rather than as a successor to any named prior system.

## 3. Method / Architecture

### 3.1 Entry point, configuration, and model access

The entry point is `src/system/main.py`, whose `main(argv)` function wires the command-line interface to the runtime. `src/system/config.py` provides the `Config` class, loaded from the environment and a `.env` file, with helpers such as `default_home()`, `load_dotenv()`, and paths for the work directory and library. `src/system/runtime.py` builds shared runtime objects used by the CLI and service startup, including the approval gate, sandbox, web researcher, deep researcher, governor, and memory.

Model access is abstracted in `src/system/model_client.py`. Its `ModelClient` interface exposes `chat`, `chat_stream`, and `chat_response`; implementations include `HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, and a `FakeClient` for testing. This separation lets the same goal loop run against different backends behind one interface.

The snapshot lists the principal models used at runtime: Muse Spark Open, served through the Baseten API, as the reasoning engine for goal understanding, interviewing, plan and DAG construction, recall and adaptation, repair of failed steps, and verification; Llama 3.2, served through local Ollama, for front-end chat; Muse Image 1.0 for optional image generation and editing; and Muse Voice Transcribe for speech-to-text. Supporting components include the Clef 9B decision model served through Modal for compact routing and ranking decisions, EmbeddingGemma 2 for embeddings, and Fish Audio for text-to-speech. Aidon has no central Aidon-hosted service in the snapshot: the application and WebUI run on the user's own computer or server, with keys kept in local configuration.

### 3.2 Goal-execution pipeline

The pipeline follows the order given in the snapshot: choose a mode, research and recall, plan, sandbox, approve, go live, and learn.

**1. Choose a mode.** Plan mode is the default. In Ask mode, `src/agentic/interview.py` runs an interview in chat rather than in cards, using `InterviewRunner` to start from a message and produce an `InterviewResult` and a verified specification. A spec sheet can also provide requirements directly. The specification model in `src/agentic/spec.py` defines `Spec`, its dictionary conversion, verification, and Markdown sheet parsing. Execute mode runs straight through. The goal then enters the `GoalRunner` in `src/agentic/loop.py`, whose `run(goal, spec, research_report, live_actions)` method coordinates the rest of the pipeline.

**2. Research and recall.** `src/agentic/research.py` implements a `Researcher` that fetches URLs and builds a `ResearchReport` from sources, so that facts are tied to source excerpts rather than to model assertion alone. `src/agentic/planning.py` supplies memory-context helpers used when planning. Memory is implemented in `src/memory/memory.py` and `src/memory/stores.py`: the `Memory` class records episodes and knowledge, supports recall over collections, and uses stores including `SQLiteStore`, `SQLiteFaissStore`, `QdrantStore`, and an in-memory store. The README describes the default preference as SQLite plus FAISS, with Qdrant as an option or fallback, and hybrid dense and sparse retrieval. The snapshot gives these components but no retrieval accuracy or recall measurements.

**3. Plan as a DAG.** Planning is handled by `PlanningMixin` in `src/agentic/planning.py`, which builds a plan and can research and replan. Plans are represented with the `DAG`, `DAGNode`, and related helpers in `src/agentic/dag.py`. A DAG supports adding, removing, modifying, and reordering nodes; validation and strict validation; topological ordering; conversion to plan steps; and adaptation of a saved experience to a new goal. `src/agentic/adapt.py` generalizes nodes from an old goal and instantiates them for a new goal, and `src/agentic/dag_store.py` provides a file-based `DagStore` for saving, listing, retrieving, learning, and deleting DAGs. The point of the DAG representation is that dependencies, deliverables, and acceptance criteria make explicit what depends on what and what "done" means for each step.

**4. Sandbox execution.** `src/capabilities/sandbox.py` defines a `Sandbox` that runs a command in an isolated workdir, with resource limits and backend selection. The snapshot lists Modal Sandbox, Docker, Bubblewrap, subprocess, and SSH to a user-operated VM as execution backends. `src/capabilities/tools.py` defines a `ToolRegistry` that executes the sandbox tools directly in the loop. Execution of a plan is coordinated by `PlanRunMixin` in `src/agentic/plan_run.py` and, for DAGs, by `DAGExecutor` in `src/agentic/dag_executor.py`, which supports checkpoints, partial results, parallel execution, and resume after interruption. The README states that only failed steps are repaired, at most 3 attempts, and that an optional model second opinion for verification is off by default.

**5. Verify by code.** Verification is implemented in `src/agentic/verify.py`. Its `verify_plan(workdir, deliverables, criteria)` function checks deliverables in the work directory against criteria, including checks for budget and currency totals, requested shopping items, and exact requested content. The design principle stated in the module is "evidence, not assertion": a step is considered done when its deliverable is present and satisfies its criteria, not when the model claims success.

**6. Approve before live action.** `src/interface/approval.py` defines the `ApprovalGate` and `Decision`. The gate asks a human a question with a kind, title, and body, and the README states that the approval card fails closed on timeout and that approvals can be given by replying approve or reject on WhatsApp or Slack. The `GoalRunner` receives a gate and uses it before live actions; only what was approved is executed live, and rollback on failure is part of the stated design.

**7. Learn and reuse.** After a successful run, `src/agentic/learn_cycle.py` runs an idle self-improvement cycle over the skill library, consolidating skills under a daily cap. `src/agentic/governor.py` implements a file-based governor with caps on calls, tokens, and learns, failing closed when a cap is exceeded. Tools and skills grow through `src/capabilities/plugins.py`, which preflights a plugin, asks for approval, and commits it only after sandbox testing and scanning for unsafe patterns; `src/capabilities/skill_lifecycle.py` tracks a skill's state, records successes and failures, and enforces a governor check on learning. The README states that a tool plugin is a directory with a manifest and module files, adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills move through candidate, validated, and trusted states, and only trusted skills enter plan prompts.

### 3.3 Supporting subsystems in the snapshot

Beyond the core loop, the snapshot includes interfaces for the WebUI, messaging, triggers, scheduler, and approval surfaces under `src/interface/`; capabilities for search, voice, GitHub, email, image generation, charts, Unity, Playwright MCP, SAM, video, and related tools under `src/capabilities/`; and social publishing and YouTube search, metadata, and transcripts under `src/social/`. These subsystems are listed in the tree, but the flow-critical signatures in the snapshot do not specify how every one of them is used in every run, so this paper does not claim a specific end-to-end behavior for each.

## 4. Evaluation

The snapshot gives no benchmark numbers, accuracy figures, or speed claims for Aidon. It gives no controlled comparison against other agents, no task-success rate, no token or latency measurements, and no user-study results. Any such numbers would have to be invented, and this paper does not invent them.

What the snapshot does establish is capability presence, not measured performance:

- **Modes and specification.** Plan mode is the default; Ask mode interviews the user to a verified specification; Execute mode runs straight through. The interview and spec modules are present in the tree.
- **Research and recall.** A researcher fetches sources and builds a report; memory stores and hybrid retrieval are present. The snapshot does not measure how often recalled facts are correct or how well research reports cover a question.
- **Planning and DAG reuse.** DAG construction, validation, topological ordering, adaptation, and a DAG store are present. The snapshot does not measure how often an adapted DAG succeeds on a new goal.
- **Sandbox and verification.** Sandbox execution, checkpointed DAG execution with resume, and code-based verification of deliverables are present. The snapshot does not measure verification precision or recall.
- **Approval.** The approval gate is present and described as fail-closed on timeout. The snapshot does not measure how often approvals are given or how quickly decisions are made.
- **Learning.** The learn cycle, governor, plugin preflight and adoption, and skill lifecycle are present. The snapshot does not measure whether learned skills improve later runs.

The README states that the demo uses Meta's Model API at runtime for Muse Spark reasoning and optional Muse Image and transcription, alongside supporting services. The snapshot also includes a link to a three-minute demo video marked "coming soon," and a standalone intro deck. These are presentation artifacts, not measurements of system performance.

In short, the evaluation supported by the snapshot is a structural one: the components needed for the pipeline exist and are wired into a `GoalRunner`, a `Config`, a model client, a memory system, a sandbox, and an approval gate. Whether the assembled system reliably completes real goals, at what cost, and with what error rate, is not established by the snapshot.

## 5. Limitations

The snapshot itself states the main limitations:

- **Incomplete implementation.** Aidon is experimental, built during a ten-day hackathon, and "not all planned agentic capabilities are implemented yet." Components are described as continuing to be tested as more features are added.
- **Bounded repair.** Only failed steps are repaired, at most 3 attempts. A goal that needs more than three repairs of a step, or that requires a different plan structure, is not guaranteed to succeed.
- **Approval bottleneck by design.** Every consequential action requires human review. This protects against unapproved live actions, but it also means autonomy is deliberately limited: the agent does not go live on its own.
- **Verification is code-based, not universal.** `verify_plan` checks deliverables against explicit criteria in the workdir. Criteria that are not expressed in code, or deliverables whose correctness cannot be checked from files and totals, are not verified by this mechanism.
- **Future items are not built.** The README lists post-hackathon ideas that are not in the repository or are only partly present: procedural 3D game-asset generation (cube, sphere, and cylinder primitives exist, but arbitrary meshes do not); a dedicated live toolset distinct from sandbox tools; a stronger Tier-2 sandbox backend behind the isolation seam; deterministic plan validation tying plan, ledger, and deliverables by code before approval; and a biological simulation layer with a fruit-fly connectome. The snapshot does not claim these as capabilities.
- **Local and provider-dependent setup.** Aidon runs on the user's own machine or server. If Modal is selected, sandbox work is sent to Modal; integrations such as Fish Audio, Gmail, and Slack send the data required for that feature to their providers. Keys are kept in local configuration outside the repository, so setup requires the user's own endpoint, key, and model name.
- **No quantitative evidence.** As noted in Section 4, the snapshot reports no benchmarks, so claims about accuracy, speed, token savings, or superiority over other agents would be unsupported.

## 6. Conclusion

Aidon is a snapshot of an agent built around a simple idea: let a user state a goal in natural language, and make the agent responsible for turning that goal into a verified specification, a DAG plan, a sandboxed execution, code-based verification, and a human-approved live action, then learn from successful runs. Its contribution in the snapshot is architectural: a `GoalRunner` that ties together interview, research, recall, planning, sandbox execution, verification, approval, and learning, with tools and skills adopted only after sandbox testing, scanning, and human approval. The snapshot shows the pipeline and its components; it does not yet show measured evidence that the assembled system reliably outperforms simpler approaches, and the authors of the snapshot are explicit that the system is experimental and incomplete. Aidon's value, on the evidence available, is as a concrete, human-in-the-loop design for verifiable goal execution, not as a demonstrated benchmark result.

## References

- Aidon repository, OppaAI/Aidon, pinned snapshot at commit `5ecbbdec`, 2026-11-04. Source tree under `src/`, including `src/system/`, `src/agentic/`, `src/memory/`, `src/capabilities/`, `src/interface/`, and `src/social/`.
- Aidon README. Project description, four hackathon capabilities, goal-execution pipeline, models, supporting stack, layout, quickstart, and future work.
- Aidon `docs/FEATURES.md`. The four hackathon capabilities and workflow diagrams.
- Aidon `docs/INSTALLATION.md`. Prerequisites, setup, and launch.
- Aidon `docs/CONFIGURATION.md`. Models, `.env`, and the Aidon home.
- Aidon `docs/USAGE.md`. WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
- Aidon `docs/SECURITY.md`. Trust boundaries and safe operation.
- Aidon `docs/ARCHITECTURE.md`. Run order, components, storage, and security boundaries.
- Aidon `docs/ROADMAP.md`. What is built, what is not built yet, and what is post-hackathon.
- Flow-critical source signatures in the snapshot: `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.