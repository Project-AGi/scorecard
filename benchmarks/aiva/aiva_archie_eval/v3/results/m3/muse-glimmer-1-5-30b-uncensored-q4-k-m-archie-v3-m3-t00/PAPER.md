# Aidon: A Human-Gated Autonomous Agent for Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent that takes a goal expressed in plain natural language and carries it through planning, sandboxed execution, verification, human approval, live execution, and learning. Built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and released as an experimental system, Aidon is intended for users who may not know how to write effective prompts or guide an AI through multi-step work. Its central design is a goal-execution pipeline in which a goal is first clarified, when needed, into a verified specification; researched and recalled from prior episodes and knowledge; planned as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria; executed first in a sandbox; verified by code against those criteria; repaired only where steps fail, with at most three attempts; and presented for human approval before any live action. Only approved work is executed live, with verification and rollback on failure. Successful workflows are persisted as DAGs and skills so that similar goals can reuse and adapt them. Aidon uses Muse Spark Open as its main agentic reasoning model, with supporting models and services for chat, decision routing, embeddings, memory, speech, images, and sandboxed execution. The snapshot provides no benchmark measurements, so this paper describes the architecture and intended behaviour as documented, without claiming measured accuracy or speed.

## Introduction

Many people want AI assistance with complex, multi-step tasks but do not know how to formulate prompts or supervise an agent through the necessary steps. Aidon addresses this gap by letting a user state a goal in natural language — in chat, on WhatsApp or Slack, or on the command line — and then planning, building the capabilities it needs, and validating its work.

The snapshot presents Aidon as an autonomous agent for safe, verifiable goal execution. Its stated contributions are fourfold:

1. **Natural-language and interview input.** Goals are understood in plain language, and an interview can fill in missing details so that non-programmers can drive the agent by talking to it.
2. **Growth of capabilities through tools and skills.** Aidon can draft, sandbox-test, and adopt tools and skills that plug into its workflows, including niche tools tailored to a user's task.
3. **Human-in-the-loop decision-making.** Consequential actions pass through human review and approval before going live, with verification and rollback on failure.
4. **DAG generation and reuse after successful runs.** Plans are represented as DAGs, and eligible successful workflows are saved and recalled for similar goals.

Aidon is described as still under active development, built in ten days for the hackathon, with not all planned agentic capabilities implemented yet. This paper therefore treats Aidon as a documented system snapshot, not as a mature or benchmarked product.

## Related Work

Aidon belongs to the general family of autonomous agents that accept a user goal, decompose it into steps, use tools, and execute actions in an environment. Within that broad family, Aidon's distinguishing documented choices are its emphasis on a DAG representation of plans, code-based verification of deliverables, sandbox-first execution, a fail-closed human approval gate, and persistence and adaptation of successful workflows.

Other approaches to autonomous agents commonly rely on linear plans, model-judged success, or direct live execution. Aidon instead separates planning, sandboxed execution, verification, approval, and live execution into distinct stages, and it restricts only failed steps to repair. Its memory design — SQLite with FAISS, with Qdrant as an alternative backend, and hybrid recall over episodes and knowledge — is presented as a mechanism for reusing prior work rather than as a claim of superiority over other memory systems.

No specific prior papers are cited in the snapshot, and this paper invents none. Aidon should be understood from its own README, documentation, and source signatures: a hackathon-built, experimental agent whose novelty claim, as documented, is the combination of interview-driven specification, DAG planning, sandbox verification, human approval, and workflow reuse in a single pipeline.

## Method / Architecture

### Overview

Aidon is organised in `src/` into five groups: `src/system/` for configuration, model clients, and the entry point; `src/agentic/` for the goal loop, DAG, interview, validation, budgets, trace, and research; `src/capabilities/` for sandbox and execution, tools and plugins, search, voice, and other capabilities; `src/interface/` for the WebUI, messaging, API, MCP, triggers, scheduler, and approval; and `src/memory/` for stores, embeddings, knowledge, experience, and redaction. The entry point is `src/system/main.py`, which wires the `GoalRunner`, sandbox, model client, memory, and approval gate together.

The main agentic model is Muse Spark Open, served through the Baseten API, used for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases may use a fast model tier. Llama 3.2, served through local Ollama, handles front-end chat. Clef 9B, served through Modal, handles compact routing and ranking decisions such as intent routing and workflow selection. EmbeddingGemma 2 provides embeddings for memory. Muse Image 1.0 generates and edits images when a workflow requires them; Muse Voice Transcribe provides speech-to-text; Fish Audio provides text-to-speech; and SAM is used for segmentation in video editing workflows. Aidon has no central Aidon-hosted service: it runs on the user's own computer or server, with Modal used only when the user selects it for remote sandbox or Clef inference.

### Goal-execution pipeline

The pipeline proceeds in order from the user's goal to completion:

**1. Choose a mode.** Plan mode is the default. In Plan mode, Aidon proceeds directly to research, recall, and planning. Ask mode is a guided interview that turns chat answers into a verified spec before planning. A user may also attach a spec sheet to provide requirements, or run straight through in Execute mode. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

**2. Interview and verified specification.** In Ask mode, `InterviewRunner` conducts an interview in chat, not in cards, and produces a `Spec` — a verified goal specification model with Markdown sheet parsing (`spec_sheet`, `parse_spec_sheet`). The interview can prefill from a previous spec, record exchanges, and save the resulting spec. This stage exists so that missing details are filled in before planning, rather than guessed during execution.

**3. Research and recall.** Before planning, Aidon performs web search and YouTube research, plus hybrid recall over past episodes and knowledge. The `Researcher` fetches sources and builds a `ResearchReport` of facts with sources, not model assertions; facts are admitted only if a source excerpt contains them. Recall uses the memory system: `Memory` records and recalls points across collections, with hybrid dense and sparse ranking in the stores. The planning mixin queries memory for relevant context and failure lessons before constructing a plan.

**4. Plan as a DAG.** Planning produces steps, deliverables, and acceptance criteria as a DAG, not a loose list. The `DAG` class supports adding, removing, modifying, and reordering nodes, validation, topological ordering, and conversion to plan steps. `PlanningMixin._plan` constructs the plan, and `_research_and_replan` can research and replan when needed. A saved experience can be adapted to a new goal with `adapt_dag` and `adapt_experience`, generalising nodes and instantiating templates, rather than replaying a past workflow blindly. Multiple DAGs can be composed with `compose_dags` and `combine_dags`.

**5. Sandbox execution.** Work runs first in a sandbox. The `Sandbox` class runs a command in an isolated workdir, with resource limits and backends including Modal Sandbox, Docker, subprocess, and a VM over SSH, as well as Bubblewrap for local execution. The `ToolRegistry` provides the sandbox tools the loop executes directly, confined to the workdir. The `DAGExecutor` executes DAG nodes with crash-resume checkpoints, supporting sequential and parallel execution and resuming from checkpoints. `PlanRunMixin._execute_plan` coordinates plan-wide validation, repair, and execution.

**6. Verification by code.** After sandboxed execution, Aidon verifies deliverables by code, not by assertion. `verify_plan` checks criteria against the workdir, including deliverable contents, budget and currency criteria, requested shopping items, and exact-content criteria. An optional model second opinion exists but is off by default. Only failed steps are repaired, at most three attempts, using `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` in the run types.

**7. Human approval.** Before any live action, a single decision card is presented through the `ApprovalGate`. The gate asks for a decision with a timeout and fails closed on timeout: if no decision arrives, the action does not go live. Approvals can also be given by replying approve or reject on WhatsApp or Slack. A `Governor` enforces file-based caps on calls, tokens, and learns, failing closed when caps are exceeded.

**8. Live execution.** Only what was approved is executed live. Live execution is followed by verification, with rollback on failure. The `GoalRunner.run` method takes the goal, spec, research report, and live actions, and orchestrates the full loop: plan, execute in sandbox, verify, approve, learn.

**9. Learning and reuse.** After successful runs, eligible workflows are persisted. `DagStore` saves DAGs for the WebUI DAG editor and can learn a goal's nodes. `learn_cycle` runs an idle self-improvement cycle over the skill library. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts. Tools and plugins follow a similar discipline: a plugin is a directory with a manifest and module files, tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. The `PluginRegistry` manages adoption, preflight, and calling plugin tools. Persisted DAGs and skills are recalled and adapted for similar goals, reducing repeated planning work.

### Supporting mechanisms

Several supporting components bound the pipeline. Budgets and trace modules record run cost and progress. The memory system supports SQLite+FAISS preferred, with Qdrant fallback, and automatic backend selection that preserves an existing Qdrant store, otherwise prefers SQLite+FAISS and falls back to Qdrant, then plain SQLite. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is not enabled. The interface layer provides the WebUI, messaging, v1 API, MCP, triggers, scheduler, and run control. Optional integrations include Tavily or SearXNG for web search, YouTube Data API, Gmail API, Slack API, Playwright MCP for browser automation, Three.js and three-vrm for an optional 3D avatar viewer, and FFmpeg and Pillow for video and image processing. These require their own local configuration or credentials when used.

## Evaluation

The snapshot provides no benchmark numbers, accuracy figures, or speed claims, and this paper invents none. Evaluation here is therefore descriptive: what Aidon can do, as documented in the snapshot, and what evidence the snapshot does and does not provide.

**What Aidon can do, as documented.** Aidon accepts goals in natural language through the WebUI, CLI, WhatsApp, or Slack. It can interview a user to produce a verified spec, research the web and YouTube with sourced facts, recall past episodes and knowledge, plan a DAG with dependencies, deliverables, and acceptance criteria, execute in a sandbox, verify deliverables by code, repair only failed steps up to three attempts, require human approval before live action, execute approved live actions with verification and rollback, and persist successful DAGs and skills for reuse. It can create and adopt tools and plugins through sandbox testing, scanning, and human approval, and it can use image generation, speech-to-text, text-to-speech, and segmentation when a workflow requires them.

**What the snapshot does not measure.** The snapshot contains no controlled evaluation of task success rate, planning quality, verification precision, repair effectiveness, recall quality, token or time savings from reuse, or comparison against other agents. The README states that the demo video is coming soon and that the implementation is still under development, with components continuing to be tested as features are added. The presence of modules named `benchmark.py`, `eval.py`, `autonomy_metrics.py`, and `metrics.py` in the tree indicates that measurement infrastructure exists in the codebase, but the snapshot provides no results from them. Any claim that Aidon is faster, cheaper, or more accurate than alternatives would therefore be unsupported by the snapshot.

**Honest reading.** The strongest evidence in the snapshot is structural: the pipeline stages, verification functions, approval gate, sandbox isolation, and DAG persistence are present as code and documented as the intended flow. Whether that structure delivers reliable goal completion in practice is not established by the snapshot.

## Limitations

Aidon is experimental and was built in ten days for a hackathon. The README states that not all planned agentic capabilities are implemented yet, and the roadmap distinguishes what is built from what is not built yet and what is post-hackathon.

Specific limitations grounded in the snapshot include:

- **Incomplete planned capabilities.** Post-hackathon items are ideas only: procedural 3D game-asset generation (only cube, sphere, and cylinder primitives exist; arbitrary meshes are not usable yet), a dedicated live toolset as a subsystem, a stronger Tier-2 sandbox backend, deterministic plan validation with a canonical plan format and cross-file validator, and a biological simulation layer. Small parts of the first two exist; the rest are not in the repository.
- **Dependence on external services and credentials.** Muse Spark Open, Muse Image 1.0, and Muse Voice Transcribe require the Meta Model API; Clef 9B requires Modal; Fish Audio, Gmail, Slack, YouTube, Tavily or SearXNG, and Playwright MCP each require their own configuration or credentials. Aidon has no central hosted service, so setup and keys are the user's responsibility.
- **Human approval is a bottleneck by design.** Every consequential action requires human review, and the approval card fails closed on timeout. This protects against unproven live actions but limits fully autonomous operation.
- **Repair is bounded.** Only failed steps are repaired, at most three attempts. Goals requiring more extensive replanning may fail rather than succeed.
- **Verification is code-based but not universal.** `verify_plan` checks deliverables, criteria, budgets, and content, but the snapshot does not show that every kind of goal can be expressed as checkable criteria.
- **No measured performance.** As noted in Evaluation, the snapshot provides no benchmark results, so reliability, cost, and speed remain unquantified.

## Conclusion

Aidon is a hackathon-built, experimental autonomous agent whose contribution is a complete, documented pipeline from natural-language goal to verified, human-approved completion: interview to a verified spec, research and recall, DAG planning, sandbox execution, code-based verification, bounded repair, fail-closed human approval, live execution with rollback, and learning of reusable DAGs and skills. Its architecture separates these stages explicitly, using Muse Spark Open for agentic reasoning, Clef 9B for routing, EmbeddingGemma 2 and a SQLite+FAISS/Qdrant memory for recall, and sandboxed execution for safety. The snapshot establishes the design and its components; it does not yet establish measured performance. Aidon's value in the snapshot is therefore as a concrete, inspectable design for safe, verifiable goal execution, with clear limits on what is built, what is not, and what remains to be measured.

## References

- Aidon repository, OppaAI/Aidon, pinned snapshot commit 5ecbbdec, 2026-11-04. The repository root, including README, `src/` layout, and flow-critical file signatures.
- Aidon README. Project description, hackathon context, four showcased capabilities, model stack, quickstart, layout, and post-hackathon future items.
- Aidon `docs/FEATURES.md`. The four hackathon capabilities and Mermaid workflow diagrams.
- Aidon `docs/ARCHITECTURE.md`. Run order, components, storage, and security boundaries.
- Aidon `docs/USAGE.md`. WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
- Aidon `docs/INSTALLATION.md`. Prerequisites, setup, and launch.
- Aidon `docs/CONFIGURATION.md`. Models, `.env`, and the Aidon home.
- Aidon `docs/SECURITY.md`. Trust boundaries and safe operation.
- Aidon `docs/ROADMAP.md`. What is built, what is not built yet, and what is post-hackathon.
- Aidon source tree (`src/`). System, agentic, capabilities, interface, memory, and social modules, including `src/system/main.py`, `src/agentic/loop.py`, `src/agentic/dag.py`, `src/agentic/verify.py`, `src/capabilities/sandbox.py`, `src/capabilities/plugins.py`, `src/interface/approval.py`, and `src/memory/memory.py`.