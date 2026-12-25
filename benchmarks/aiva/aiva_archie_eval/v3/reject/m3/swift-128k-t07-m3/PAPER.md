# Aidon: A Human-in-the-Loop Autonomous Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent that accepts a user's goal in natural language and attempts to turn it into a verified, executable workflow. It supports chat, WhatsApp, Slack, and command-line inputs, and can operate in Plan, Ask, or Execute modes. In Ask mode, an interview produces a verified specification; in Plan mode, the agent recalls memory, performs web and YouTube research, and constructs a directed acyclic graph of steps with deliverables and acceptance criteria. The plan is executed in a sandboxed environment using local, Docker, Modal, subprocess, or SSH backends, with code-based verification and limited repair of failed steps. Before any live action, a human approval gate presents a decision card and fails closed on timeout. Only approved actions are executed live, with verification and rollback on failure. Successful workflows and newly created tools or skills are persisted, enabling future goals to reuse and adapt prior DAGs. Aidon uses a configurable model stack, including Muse Spark Open for agentic reasoning, Llama 3.2 for lightweight chat, Clef 9B for routing decisions, EmbeddingGemma 2 for memory embeddings, and optional Muse Image, Muse Voice Transcribe, SAM, and Fish Audio capabilities. The system is designed around safety, verifiability, and human consent, with no central hosted service required.

## 1. Introduction

Many users want AI systems to accomplish complex tasks, but they may not know how to write effective prompts or guide an agent through the necessary steps. Aidon addresses this problem by letting a user express a goal in natural language while the agent attempts to determine the workflow needed to complete the goal. The goal may be supplied through a WebUI, a command-line interface, WhatsApp, or Slack.

Aidon contributes a goal-execution pipeline that combines several safety and verification mechanisms:

1. Natural-language intake, with an optional interview that produces a verified specification.
2. Research and memory recall before planning.
3. Planning as a directed acyclic graph, with steps, dependencies, deliverables, and acceptance criteria.
4. Sandbox execution before any live action.
5. Code-based verification, limited repair, and an optional model second opinion that is off by default.
6. A human approval gate that fails closed on timeout.
7. Live execution only of approved actions, with verification and rollback on failure.
8. Persistence of successful workflows and newly adopted tools or skills for future reuse.

The pinned snapshot describes Aidon as experimental. It was built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and not all planned agentic capabilities are implemented yet.

## 2. Related Work

Aidon belongs to the broader family of autonomous agent systems that combine language models, tool use, memory, and execution. General approaches to autonomous agents often include conversational assistants, planning modules, retrieval-augmented memory, tool invocation, sandboxed code execution, and human approval mechanisms.

Aidon relates to these approaches in several ways. Like conversational agents, it accepts natural-language input and can interview the user for missing details. Like retrieval-augmented systems, it maintains memory and recalls prior episodes, knowledge, and workflows. Like tool-using agents, it can call tools, create plugins, and adopt skills. Like safe execution systems, it separates sandboxed work from live action and requires human approval before consequential actions.

Aidon's distinguishing emphasis, as described in the snapshot, is the combination of DAG-based planning, sandbox-first execution, code-based verification, human approval, and workflow learning within a single goal-execution pipeline. The snapshot does not compare Aidon to other systems through benchmark results.

## 3. Method / Architecture

Aidon's architecture is organized around a goal-execution pipeline. The source layout groups the system into `src/system/`, `src/memory/`, `src/agentic/`, `src/interface/`, `src/capabilities/`, and `src/social/`. The core runtime is constructed from configuration, a model client, a sandbox, an approval gate, memory, and the `GoalRunner` loop.

### 3.1 Input, Mode Selection, and Specification

A user gives Aidon a goal in plain language. The snapshot describes supported input surfaces including WebUI, command-line chat, WhatsApp, and Slack.

Aidon supports mode selection:

- **Plan mode** is the default.
- **Ask mode** performs a guided interview that turns chat answers into a verified specification.
- **Execute mode** runs straight through, as described in the README.
- An attached spec sheet can also provide requirements.

The interview process is implemented in `src/agentic/interview.py`. `InterviewRunner` can start from a message, ensure a template, load an attached spec sheet, prefill from previous state, and save a spec. The specification model is defined in `src/agentic/spec.py`, where `Spec` can be serialized, deserialized, verified, and rendered as a spec sheet.

### 3.2 Configuration, Model Client, and Runtime Construction

Aidon loads configuration from the environment and `.env` files through `src/system/config.py`. The `Config` object manages the Aidon home, workdir, library directory, ingest path, and home initialization.

Model access is abstracted in `src/system/model_client.py`. The `ModelClient` interface provides chat, streaming chat, and tool-capable chat responses. Concrete clients include `HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, and `FakeClient`. Tool-call parsing is supported for native and OpenAI-style tool calls.

`src/system/runtime.py` provides shared construction helpers for CLI and service startup. It constructs memory, sandboxes, approval gates, web researchers, deep researchers, and governors. The main entry point, `src/system/main.py`, parses the command line, constructs the runtime, and invokes the goal loop.

The README describes the model stack used by Aidon:

- Muse Spark Open, from the Baseten API, is the main agentic reasoning model.
- Llama 3.2, served through local Ollama, handles lightweight front-end chat.
- Clef 9B handles compact routing and ranking decisions, including intent routing and workflow selection.
- EmbeddingGemma 2 is used for memory embeddings.
- Muse Image 1.0 is an optional image generation and editing tool.
- Muse Voice Transcribe provides speech-to-text.
- SAM is used for segmentation, described in the README for video editing.
- Fish Audio provides text-to-speech.

### 3.3 Research and Memory Recall

Before planning, Aidon can perform research and recall. The README describes web search and YouTube research, plus hybrid recall over past episodes and knowledge. The snapshot states that facts are used only if a source excerpt contains them.

`src/agentic/research.py` defines a `Researcher` that can fetch URLs and produce a `ResearchReport` with sources. It supports timeouts, allowlists, grants, parallel tools, local access policy, and caching.

Memory is implemented in `src/memory/`. The `Memory` class records and recalls points across collections, including short-term, episodic, and knowledge-oriented records. It supports conversation history, conversation context, summaries, forgetting, pruning, and promotion to long-term memory.

`src/memory/stores.py` defines storage adapters: in-memory, SQLite, SQLite+FAISS, and Qdrant. Search combines dense vector search with sparse retrieval. The README states that the default preference is SQLite+FAISS, with Qdrant fallback and plain SQLite as a further fallback. The backend can be forced with `AIDON_MEMORY_BACKEND`.

`src/memory/embedder.py` is referenced by the memory system for embedding text and images into dense vectors. The README identifies Google EmbeddingGemma 2 as the embedding model, loaded locally through Sentence Transformers and PyTorch. Optional FastEmbed/SPLADE can add learned sparse retrieval; keyword vectors are used when it is not enabled.

### 3.4 DAG Planning and Workflow Adaptation

Aidon plans as a directed acyclic graph, not as a loose list. The README states that plans contain steps, deliverables, and criteria, with dependencies.

`src/agentic/dag.py` defines `DAG` and `DAGNode`. A DAG can snapshot, add, remove, modify, reorder, validate, and topologically order nodes. It can convert to plan steps and compute levels. It also supports adapting a saved DAG to a new goal, composing DAGs, and combining DAGs with a join step.

`src/agentic/planning.py` contains the planning mixin used by `GoalRunner`. It constructs plans, incorporates memory context, research context, failure lessons, and skill context, and can research and replan.

`src/agentic/adapt.py` implements adaptation of saved workflows to new goals. It computes distinctive words, maps words from an old goal to a new goal, generalizes nodes, instantiates templates, and adapts tools and skills. The goal is to reuse prior successful workflows while adjusting them to the new goal.

`src/agentic/dag_store.py` provides a file-based DAG library. It can list, get, save, learn, and delete DAGs. The README states that eligible successful workflows are saved and can be recalled and adapted to similar goals.

### 3.5 Sandbox Execution, Verification, and Repair

After planning, Aidon executes in a sandbox before live action. The README lists Modal Sandbox, Docker, subprocess, and VM-over-SSH as execution environments. The supporting stack also mentions Bubblewrap and Docker for local execution, and an SSH connection to a VM the owner already operates.

`src/capabilities/sandbox.py` defines `Sandbox`, which runs a command in an isolated workdir. It supports a workdir, timeout, memory, CPU, file-size limits, backend selection, network availability, and isolation requirements. It can apply resource limits and construct backend-specific command arguments, including Bubblewrap arguments.

`src/agentic/dag_executor.py` defines `DAGExecutor`, which executes a DAG with crash-resume checkpoints. It can execute sequentially, execute in parallel, and resume from partial results. Checkpoints are keyed by node identity and DAG fingerprint.

`src/capabilities/tools.py` defines sandbox tools that the loop executes directly. `ToolRegistry` calls tools by name within the workdir, with sandbox, versioned writes, and network availability context.

Verification is implemented in `src/agentic/verify.py`. The verifier checks deliverables and criteria using evidence from files and workdir contents. It can read deliverables, extract text from PDFs and office files, check binary text, inspect ledgers, and evaluate currency, shopping-item, and exact-content criteria. `verify_plan` checks a plan's deliverables against criteria.

The README states that sandbox execution is verified by code, with an optional model second opinion that is off by default. Failed steps are repaired, at most 3 attempts. `src/agentic/run_types.py`, referenced by the loop and plan execution mixins, defines `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`.

`src/agentic/plan_run.py` contains the plan-wide execution coordinator. `PlanRunMixin._execute_plan` coordinates plan execution, using verification, approval decisions, and plan repair limits.

### 3.6 Human Approval

Aidon keeps a human in the loop for consequential actions. The README states that every consequential action passes through human review and approval before it goes live.

`src/interface/approval.py` defines `ApprovalGate` and `Decision`. The gate asks for a decision with a kind, title, and body. It supports a timeout and a policy. The README states that the approval card fails closed on timeout.

The README also states that approvals can be given by replying approve or reject on WhatsApp or Slack.

### 3.7 Live Execution and Rollback

After approval, Aidon executes only what was approved. The README states that live execution is followed by verification and rollback on failure.

The goal loop in `src/agentic/loop.py` is the central runtime component. `GoalRunner` receives the model client, sandbox, approval gate, home, memory, conversation identifier, plugins, execution backend, budget, trace, model verifier, semantic router, run control, researcher, extra tools, router, versioned writes, network availability, guidance, image paths, web research options, callbacks, allowed side-effect tools, gate context, thinking limits, research mode, deep researcher, deadline, mode, interview questions, resume data, Clef client, acquisition governor, and conversation thread identifiers.

`GoalRunner.run` takes a goal, spec, research report, and live actions. It coordinates chat phases, memory-augmented goal chat, backend naming, join-step proposals, image-edit goal detection, and composed plans from experiences.

### 3.8 Learning, Persistence, and Capability Growth

Aidon is designed to learn from successful runs. The README states that the agent persists the DAG and new skills, so the next similar goal can reuse and adapt prior work.

`src/agentic/dag_store.py` persists DAGs. `src/agentic/learn_cycle.py` implements an idle self-improvement cycle over the skill library. It can consolidate skills, apply survivor notes, and respect a maximum number of learns per day.

`src/capabilities/skill_lifecycle.py` defines `LifecycleStore`, which records skill state, successes, failures, learns, and governor checks. The README describes a skill lifecycle of candidate, validated, and trusted, with only trusted skills entering plan prompts.

`src/capabilities/plugins.py` implements the tool, skill, and plugin system. A plugin is a directory with a manifest and module files. Plugins are tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. Once adopted, their tools are usable in the current run and later goals.

`PluginRegistry` loads plugins, exposes tool names, identifies tool ownership, provides skill texts, tracks trusted skill stems, calls tools, constructs tool contexts, and adopts new plugins. Preflight checks produce findings and approval gates. Committing a plugin records test evidence and updates the registry.

`src/agentic/governor.py` implements file-based caps that fail closed. `Governor` checks and records calls, tokens, and learns per conversation.

### 3.9 Interfaces, Messaging, and Supporting Capabilities

Aidon exposes multiple interfaces. The `src/interface/` directory includes WebUI components, messaging, v1 API, MCP client and server components, triggers, scheduler, approval, run control, interview store, preapproval, practice, reporting, and result delivery modules.

The README describes WebUI, CLI, WhatsApp, Slack, v1 API, MCP, triggers, scheduler, budgets, trace, and security notes as part of the documented system.

The `src/capabilities/` directory includes execution, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video, webcam, computer use, documents, eBooks, office, RSS, uploads, and security-rule components. These support the agent's tools and optional integrations.

The `src/social/` directory includes one-way social publishing for Threads and Instagram, plus YouTube search, metadata, and transcript components.

## 4. Evaluation

The pinned snapshot provides functional descriptions of Aidon, but it does not provide quantitative benchmark numbers, accuracy figures, latency measurements, success rates, token-cost measurements, or speed claims. The evaluation below is therefore limited to what the snapshot directly describes.

Aidon can:

- Accept goals in natural language through WebUI, command line, WhatsApp, or Slack.
- Operate in Plan mode by default, with Ask mode for guided interviews and Execute mode for direct execution.
- Produce a verified specification from an interview or an attached spec sheet.
- Use a configurable model stack for agentic reasoning, lightweight chat, routing, embeddings, image generation, speech-to-text, segmentation, and text-to-speech.
- Research the web and YouTube before planning.
- Recall memory using hybrid dense and sparse retrieval over SQLite+FAISS, Qdrant, or plain SQLite.
- Maintain conversation history, episodic memory, knowledge records, summaries, and retention-based pruning.
- Plan workflows as DAGs with steps, dependencies, deliverables, and acceptance criteria.
- Adapt saved DAGs to new goals instead of replaying them blindly.
- Execute plans in sandboxed environments, including Modal, Docker, subprocess, Bubblewrap, and SSH-targeted VM execution.
- Apply resource limits to sandbox execution.
- Verify plans by code against deliverables and acceptance criteria.
- Use an optional model verifier, described as off by default.
- Repair failed steps, with the README stating at most 3 attempts.
- Require human approval before live action.
- Fail the approval card closed on timeout.
- Execute only approved live actions.
- Verify live execution and roll back on failure.
- Persist successful DAGs for later recall and adaptation.
- Create, test, scan, approve, and adopt plugins.
- Track skills through candidate, validated, and trusted states.
- Use only trusted skills in plan prompts, as described in the README.
- Run an idle learn cycle over the skill library.
- Apply governor caps on calls, tokens, and learns.
- Expose WebUI, messaging, v1 API, MCP, trigger, and scheduler interfaces.

The snapshot does not report measured performance for these capabilities. It also states that Aidon is under active development and that not all planned agentic capabilities are implemented yet.

## 5. Limitations

The snapshot identifies several limitations and unimplemented areas.

1. **Experimental status.** Aidon is described as experimental and built during a 10-day hackathon. Not all planned agentic capabilities are implemented yet.

2. **No quantitative evaluation in the snapshot.** The pinned snapshot does not provide benchmark numbers, accuracy figures, latency, throughput, cost, or success-rate measurements.

3. **Human approval is required for consequential actions.** The approval gate is central to the design, and it fails closed on timeout. This improves safety but requires human participation.

4. **Model and service dependencies.** The system depends on configured model endpoints, API keys, local models, embedding models, sandbox backends, and optional integrations. Some integrations require their own credentials or local configuration.

5. **No central hosted service.** Aidon is intended to run on the user's own computer or server. If Modal is selected, the configured sandbox workdir is sent to Modal for remote execution. Other integrations may send data to their respective providers.

6. **Sandbox and execution constraints.** Sandbox execution is subject to backend, timeout, memory, CPU, file-size, network, and isolation settings. The snapshot describes these controls but does not provide performance measurements for each backend.

7. **Unbuilt future capabilities.** The README lists post-hackathon ideas that are not fully built, including:
   - Procedural 3D game-asset generation beyond primitive meshes.
   - A dedicated live toolset as a subsystem distinct from sandbox tools.
   - A stronger sandbox backend behind the isolation seam.
   - Deterministic plan validation with a canonical plan format and cross-file validator.
   - A biological simulation layer involving fruit-fly connectome-inspired circuits, reinforcement learning, adaptive neural processes, and emergent decision-making.

8. **Snapshot scope.** The pinned snapshot includes signatures for flow-critical files, not full implementation bodies. Therefore, some internal behaviors are described here only to the extent that the README, source tree, and signatures support them.

## 6. Conclusion

Aidon is an experimental autonomous agent designed for safe, verifiable goal execution. It accepts natural-language goals, optionally interviews the user to produce a verified specification, researches and recalls relevant context, plans work as a DAG, executes in a sandbox, verifies results by code, requires human approval before live action, and learns from successful workflows and adopted capabilities. Its architecture emphasizes human consent, sandbox-first execution, evidence-based verification, and persistent workflow adaptation. The snapshot presents Aidon as a working research prototype rather than a fully evaluated production system, with several planned capabilities still under development.

## 7. References

1. Aidon README, pinned snapshot at commit `5ecbbdec`, 2026-11-04. Describes the project goal, hackathon context, supported models, execution backends, memory backends, demo instructions, documentation guides, layout, and future work.
2. Aidon source tree, `src/` layout in the pinned snapshot. Lists `src/system/`, `src/memory/`, `src/agentic/`, `src/interface/`, `src/capabilities/`, and `src/social/` modules.
3. Aidon core structure, v1 snapshot of signatures for flow-critical files. Provides imports, classes, and function signatures without implementation bodies.
4. Aidon repository documentation files referenced by the README: `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`.
5. OppaAI/Aidon repository, as referenced by the pinned snapshot README.