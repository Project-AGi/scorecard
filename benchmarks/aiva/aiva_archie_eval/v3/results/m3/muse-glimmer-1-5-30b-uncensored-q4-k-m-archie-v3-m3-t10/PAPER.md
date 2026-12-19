# Aidon: A Human-Gated Autonomous Agent for Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent that accepts a goal in plain natural language and attempts to complete it through planning, sandboxed execution, verification, human approval, live execution, and learning. The system is designed so that a user without programming or AI experience can describe a goal in chat, on WhatsApp or Slack, or on the command line. Aidon first clarifies the goal through a default Plan mode, an Ask mode interview that produces a verified specification, an attached specification sheet, or direct Execute mode. It then researches and recalls relevant information, constructs a plan as a directed acyclic graph (DAG) of steps with deliverables and acceptance criteria, executes the plan in an isolated sandbox, verifies results by code, repairs only failed steps, and requests human approval before any live action. Approved work is executed live, verified, and rolled back on failure where applicable. Successful workflows are persisted as DAGs and skills for reuse on similar goals. Aidon's reasoning is centred on Muse Spark Open, with supporting components for local chat, decision routing, embeddings, memory, speech, image generation, and sandboxed execution. The snapshot describes Aidon as an experimental system built between October 26 and November 4, 2026, for the Meta Global AI Developer Hackathon. The snapshot provides no benchmark measurements, accuracy figures, or speed claims.

## 1. Introduction

Many users want AI assistance with complex, multi-step tasks but do not know how to formulate effective prompts or guide an agent through a sequence of actions. Aidon addresses this gap by letting a user state a goal in natural language and then planning, building needed capabilities, executing work, verifying it, and obtaining approval before live effects.

The snapshot presents Aidon as an autonomous agent for safe, verifiable goal execution. Its stated aims are to understand goals in natural language, grow capabilities through tools and skills, keep a human in the loop for consequential decisions, and generate reusable DAG workflows from successful runs.

The contributions described in the snapshot are:

1. **Natural-language goal intake with clarification.** Plan mode is the default. Ask mode conducts a guided interview to produce a verified specification before planning. An attached specification sheet may also provide requirements, and Execute mode may run directly.
2. **DAG-based planning.** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, rather than as loose lists.
3. **Sandbox-first, human-gated execution.** Work runs in a sandbox first, is verified by code, and is approved by a human before live action. Failed steps may be repaired, at most three attempts.
4. **Capability growth under approval.** Tools and skills may be drafted, sandbox-tested, scanned for unsafe patterns, and adopted only on human approval.
5. **Learning from successful runs.** Eligible successful workflows are saved as DAGs and skills and may be recalled and adapted to similar goals.

Aidon is still under active development. The snapshot states that not all planned agentic capabilities are implemented yet.

## 2. Related Work

Autonomous agents are commonly described as systems that interpret goals, plan actions, use tools, and execute them in an environment. Aidon fits this general pattern, but the snapshot does not position it against specific published systems or cite prior work. This section therefore remains descriptive and general.

In one common approach, an agent reasons in natural language and calls tools sequentially. Aidon differs in the snapshot's description by representing plans explicitly as DAGs, by separating sandbox execution from live execution, and by requiring approval before live actions.

Another common approach stores past interactions in memory and retrieves relevant examples for later tasks. Aidon uses memory for episodes, knowledge, and saved workflows, with hybrid recall over past episodes and knowledge. The snapshot describes its memory backends and embedding model, but provides no comparative evaluation against other memory systems.

Human-in-the-loop agent designs often insert approval points before consequential actions. Aidon adopts this pattern through an approval card that fails closed on timeout and through approval by replying approve or reject on WhatsApp or Slack. The snapshot does not claim a particular human-factors evaluation.

Research-grounded agents may require facts to be supported by sources rather than by model assertion alone. Aidon's research component is described as returning facts only when a source excerpt contains them. The snapshot does not report how often this restriction succeeds or fails in practice.

Tool-using agents may also extend their own toolsets. Aidon describes a plugin and skill lifecycle in which candidates are tested and adopted only after approval. The snapshot does not compare this lifecycle with other tool-creation approaches.

No citations to real papers, authors, or prior systems are included, because the pinned snapshot does not provide them.

## 3. Method / Architecture

Aidon is organized into `src/system/`, `src/agentic/`, `src/memory/`, `src/capabilities/`, `src/interface/`, and `src/social/`. The entry point is `src/system/main.py`, with configuration in `src/system/config.py`, model access in `src/system/model_client.py`, and runtime construction in `src/system/runtime.py`. The principal goal-execution class is `GoalRunner` in `src/agentic/loop.py`.

### 3.1 Goal intake and mode selection

A user gives a goal in chat, on WhatsApp or Slack, or on the command line. The WebUI is launched at `http://127.0.0.1:8765/` by `./launch.sh`, and the command-line form is `./launch.sh goal "..."`.

The default mode is Plan mode. In Ask mode, `InterviewRunner` in `src/agentic/interview.py` conducts an interview in chat to fill missing details. The result is a verified `Spec` in `src/agentic/spec.py`, which supports serialization, verification, and Markdown specification-sheet parsing. A user may also attach a specification sheet, which `InterviewRunner` can load, or run in Execute mode.

The interview and specification components are intended to convert conversational answers into a specification before planning, so that planning starts from clarified requirements rather than from an underspecified prompt.

### 3.2 Research and recall

Before and during planning, Aidon gathers context. The snapshot describes web search and YouTube research, plus hybrid recall over past episodes and knowledge. In `src/agentic/research.py`, `Researcher` fetches sources and returns a `ResearchReport` with `Source` records. The stated rule is that facts are reported only if a source excerpt contains them.

Memory is provided by `Memory` in `src/memory/memory.py`, backed by stores in `src/memory/stores.py`. The preferred configuration is SQLite with FAISS; Qdrant is an alternative backend. Embeddings use Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch. Optional FastEmbed/SPLADE may add learned sparse retrieval; keyword vectors are used when it is not enabled. `AIDON_MEMORY_BACKEND` can force a backend.

Past successful workflows may be recalled and adapted. The adaptation code in `src/agentic/adapt.py` and `src/agentic/dag.py` generalizes saved DAG nodes, instantiates templates for a new goal, and adapts tools and skills. `DAG` supports adding, removing, modifying, and reordering nodes, validation, topological ordering, conversion to plan steps, and composition of multiple DAGs.

### 3.3 Planning as a DAG

Planning is performed by `PlanningMixin` in `src/agentic/planning.py` and the broader `GoalRunner` loop. A plan consists of steps, deliverables, and acceptance criteria, arranged as a DAG so dependencies and the meaning of "done" for each step are explicit.

Planning may draw on trusted skills, memory context, failure lessons, research context, and a specification. `PlanningMixin` includes research and replanning after a plan exists. The snapshot also lists `MAX_REPLANS` in `src/agentic/planning.py` and `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` in `src/agentic/run_types.py`, although their numeric values are not given in the signatures provided.

### 3.4 Sandbox execution

Execution begins in a sandbox. `Sandbox` in `src/capabilities/sandbox.py` runs a command in an isolated workdir and reports `SandboxResult`. The snapshot lists Modal Sandbox, Docker, subprocess, a VM over SSH, and Bubblewrap as execution options. `Sandbox` is configured with a workdir, timeout, memory, process, file-size, and CPU limits, a backend, a network flag, and an isolation requirement.

Direct sandbox tools are provided by `ToolRegistry` in `src/capabilities/tools.py`. The snapshot describes these as the tools the loop executes directly, confined to the workdir.

Plan execution is coordinated by `PlanRunMixin` in `src/agentic/plan_run.py` and by `DAGExecutor` in `src/agentic/dag_executor.py`. `DAGExecutor` supports checkpointing and crash-resume, sequential and parallel execution, and resumption from checkpoints. Only failed steps are repaired, at most three attempts, according to the README description of the loop.

### 3.5 Verification

Verification is by code, not by model assertion alone. `verify_plan` in `src/agentic/verify.py` checks deliverables and criteria in a workdir. The module includes helpers to read deliverables, extract text from PDF and Office files, and check budget, currency, shopping-item, and exact-content criteria. An optional model second opinion exists, described as off by default.

### 3.6 Human approval before live action

Before any live action, Aidon presents one decision card. `ApprovalGate` in `src/interface/approval.py` asks for a decision with a timeout and policy. The approval card fails closed on timeout. Approvals may also be given by replying approve or reject on WhatsApp or Slack.

The snapshot emphasizes that nothing unproven goes live: work runs in a sandbox first, is verified by code, and is approved by a human. A `Governor` in `src/agentic/governor.py` provides file-based caps on calls, tokens, and learns, failing closed.

### 3.7 Live execution and rollback

Only approved work is executed live. After live execution, results are verified again. On failure, rollback is applied. The snapshot does not specify every rollback mechanism in the signatures provided; it states the principle that live work is executed only after approval, verified, and rolled back on failure.

### 3.8 Learning from successful runs

After successful runs, eligible workflows are persisted. `DagStore` in `src/agentic/dag_store.py` saves and lists DAGs for the WebUI DAG editor. `Memory` records episodes and knowledge. Skills follow a candidate, validated, and trusted lifecycle; only trusted skills enter plan prompts. `LifecycleStore` in `src/capabilities/skill_lifecycle.py` records success, failure, and learning events and applies a governor check.

An idle self-improvement cycle, `run_learn_cycle` in `src/agentic/learn_cycle.py`, consolidates the skill library within daily limits.

### 3.9 Tool and skill creation

A tool plugin is a directory with a manifest and module files. `PluginRegistry` in `src/capabilities/plugins.py` loads plugins, calls their tools, and adopts new plugins through preflight and commit functions. A plugin is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. After adoption, its tools are usable immediately in the current run and in every later goal.

The snapshot lists supporting modules for plugin generation, scanning, acceptance, runtime, and discovery, and for skill import, skill libraries, and skill test backends.

### 3.10 Models and supporting stack

The main agentic model is Muse Spark Open, served through the Baseten API. It is described as the reasoning engine for goal understanding, interviewing, plan and DAG construction, recall and adaptation, repair, and verification. Lightweight phases may use a fast model tier.

Other components in the snapshot include:

- **Front-end chat:** Llama 3.2 served through local Ollama.
- **Decision model:** Clef 9B, served through Modal, for compact routing and ranking decisions such as intent routing and workflow selection.
- **Image generation and editing:** Muse Image 1.0, approval-gated and credit-aware.
- **Speech to text:** Muse Voice Transcribe.
- **Segmentation:** SAM, via the Meta Model API Responses API, for video editing.
- **Speech output:** Fish Audio text-to-speech.
- **Embeddings:** EmbeddingGemma 2.
- **Research integrations:** Tavily or SearXNG for web search; YouTube Data API for YouTube features.
- **Other optional integrations:** Gmail API, Slack API, Playwright MCP, Three.js and three-vrm for an optional 3D avatar viewer, FFmpeg and Pillow for video and image processing.

Aidon has no central Aidon-hosted service. The app and WebUI run on the user's own computer or server. If Modal is selected, the configured sandbox workdir is sent to Modal; integrations such as Fish Audio, Gmail, and Slack send the data required for that feature to their providers. Keys remain in local configuration outside the repository.

## 4. Evaluation

The snapshot describes what Aidon can do, but it does not provide benchmark results, accuracy figures, latency measurements, token counts, or comparative evaluations. No such numbers are reported here.

From the snapshot alone, the capabilities that are described are:

1. **Goal intake in natural language.** A user may give a goal in chat, on WhatsApp or Slack, or on the command line. Plan mode is the default; Ask mode produces a verified specification; a specification sheet may be attached; Execute mode may run directly.
2. **Research with source excerpts.** Aidon performs web search and YouTube research and restricts reported facts to those contained in source excerpts.
3. **DAG planning.** Plans are structured as DAGs with dependencies, deliverables, and acceptance criteria.
4. **Sandbox execution.** Work runs in Modal Sandbox, Docker, subprocess, a VM over SSH, or Bubblewrap, with resource limits and isolation configuration.
5. **Code-based verification.** Deliverables and criteria are checked by `verify_plan`, with an optional model second opinion off by default.
6. **Bounded repair.** Only failed steps are repaired, at most three attempts.
7. **Human approval before live action.** One decision card, failing closed on timeout, with approve or reject by WhatsApp or Slack reply.
8. **Live execution with rollback on failure.**
9. **Reuse of past workflows.** Successful DAGs and skills are persisted and may be recalled and adapted.
10. **Tool and skill creation under approval.** Plugins are sandbox-tested, scanned, and adopted only on human approval; skills pass through candidate, validated, and trusted states.
11. **Memory and recall.** Hybrid recall over episodes and knowledge, with SQLite+FAISS preferred and Qdrant as an alternative.
12. **Interfaces.** WebUI, command-line chat, messaging surfaces, a v1 API, and MCP components are present in `src/interface/`.

The snapshot marks Aidon as experimental and states that the demo video is coming soon. It does not report whether any specific goal was completed successfully, how often verification succeeded, or how often approval, repair, or adaptation improved outcomes. Evaluation in this paper is therefore limited to a description of the implemented pipeline and its stated rules, not to measured performance.

## 5. Limitations

The snapshot identifies several limitations and future directions:

1. **Incomplete implementation.** Aidon was built during a 10-day hackathon and is still under development. Not all planned agentic capabilities are implemented yet.
2. **Procedural 3D game-asset generation is incomplete.** Cube, sphere, and cylinder primitives exist, but a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet.
3. **No dedicated live toolset subsystem.** Individual live tools exist, such as YouTube and webcam tools, but a dedicated live toolset distinct from sandbox tools does not yet exist.
4. **Sandbox backend is a spike.** A Tier-2 backend behind the isolation seam is future work; Bubblewrap remains the default until probes indicate otherwise.
5. **Deterministic plan validation is future work.** A canonical plan format plus a cross-file validator, so plan, ledger, and deliverables agree by code before approval, is listed as post-hackathon work.
6. **Biological Simulation Layer is future work.** A fruit-fly-connectome-inspired layer exploring bio-inspired neural circuits, reinforcement learning, and emergent decision-making is listed as a long-term research direction, not as a built component.
7. **Human approval is a bottleneck by design.** Consequential actions require human review; the approval card fails closed on timeout.
8. **Local and credentialed deployment.** Aidon runs on the user's own machine or server. Optional integrations require their own local configuration or credentials, and remote execution through Modal sends the configured sandbox workdir to Modal.
9. **No measured evidence in the snapshot.** The snapshot provides no benchmark numbers, accuracy figures, or speed claims, so the practical reliability of research, planning, verification, repair, and adaptation cannot be assessed from it.

## 6. Conclusion

Aidon presents a complete goal-execution pipeline from natural-language goal to learned workflow: clarify the goal, research and recall, plan as a DAG, execute in a sandbox, verify by code, obtain human approval, execute approved work live, and persist successful workflows for reuse. Its distinguishing design choices in the snapshot are the DAG representation, the sandbox-first and human-gated boundary between rehearsal and live action, bounded repair of failed steps, and the approval-gated growth of tools and skills. The snapshot also makes clear that Aidon is an experimental hackathon system with several planned capabilities still unbuilt and with no benchmark evidence supplied.

## References

[1] Aidon Repository. Pinned snapshot, commit `5ecbbdec`, 2026-11-04. https://github.com/OppaAI/Aidon

[2] Aidon README. Project description, hackathon capabilities, quickstart, model and supporting-stack summary, layout, and post-hackathon future items.

[3] Aidon Source Tree (`TREE`). Directory structure of `src/` for the `agentic`, `capabilities`, `interface`, `memory`, `social`, and `system` groups.

[4] Aidon Core Structure (`STRUCTURE`). Signatures for the 24 flow-critical files, including `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.

[5] Aidon Documentation Index (from README). `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`.