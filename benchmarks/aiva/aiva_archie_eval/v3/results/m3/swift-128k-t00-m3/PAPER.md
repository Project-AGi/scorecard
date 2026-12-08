# Aidon: An Experimental Autonomous Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent for safe, verifiable goal execution. It accepts a user's goal in natural language through chat, WhatsApp, Slack, or a command-line interface, and converts that goal into a directed acyclic graph (DAG) of steps with deliverables and acceptance criteria. Before any consequential live action, Aidon runs work in a sandbox, verifies results by code, repairs failed steps with bounded attempts, and presents a human approval card that fails closed on timeout. Only approved actions are executed live, with verification and rollback on failure. The system combines a main agentic model, local conversational models, decision-routing models, embedding-based memory, and optional speech, image, segmentation, and transcription capabilities. It can interview users to produce a verified specification, recall past episodes and knowledge, research sources, generate and adapt workflows, and grow its own tool and skill library through sandbox-tested, scanned, and human-approved plugins. Successful workflows are persisted and can be reused for similar goals. The snapshot describes a file-based, locally configurable architecture with SQLite/FAISS or Qdrant memory, Modal/Docker/subprocess/SSH execution backends, and approval-gated live execution. It is presented as a research prototype for human-supervised autonomous agents, not as a benchmarked production system.

## Introduction

Aidon addresses a practical problem in autonomous AI agents: many users want AI to accomplish complex tasks, but they may not know how to write effective prompts, decompose tasks, or guide an agent through the necessary steps. Aidon is designed so that a user can express a goal in plain natural language, while the agent handles planning, capability acquisition, execution, verification, and learning.

The snapshot describes Aidon as an experimental system built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026. Its central contribution is a goal-execution pipeline that keeps the human in the loop while allowing the agent to plan and act. The pipeline has four emphasized capabilities:

1. **Natural-language and interview input.** Aidon can accept goals in plain language and can interview the user to fill in missing details. Plan mode is the default. Ask mode performs a guided interview that produces a verified spec before planning. An attached spec sheet can also provide requirements, and Execute mode can run straight through.
2. **Self-grown capabilities.** Aidon can draft, sandbox-test, scan, and adopt tools and skills. A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
3. **Human-in-the-loop decision making.** Consequential actions pass through human review and approval before going live. Work runs in a sandbox first, is verified by code, and failed steps are repaired with bounded attempts. The approval card fails closed on timeout, and approvals can be given by replying approve or reject on WhatsApp or Slack.
4. **DAG workflow generation and reuse.** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.

The system is not described as a fully autonomous production agent. It is a human-supervised agent whose live actions are approval-gated and whose learning is constrained by sandboxing, verification, and governance.

## Related Work

Aidon relates to several general approaches to autonomous agents, without depending on any single prior system.

- **Natural-language agent interfaces.** Many agent systems accept goals or instructions in natural language. Aidon extends this by supporting chat, WhatsApp, Slack, and command-line entry, and by offering an interview mode that converts conversational answers into a verified specification.
- **Planning and workflow representation.** Agent systems often use plans, task graphs, or tool-call sequences. Aidon represents plans as DAGs with steps, dependencies, deliverables, and acceptance criteria, and it persists successful workflows for later adaptation.
- **Tool use and capability growth.** Some agents can call external tools or learn new skills. Aidon treats tools and skills as adoptable capabilities: plugins are sandbox-tested, scanned, and approved before their tools become usable.
- **Memory and retrieval.** Agent systems may use episodic memory, knowledge bases, or retrieval-augmented generation. Aidon uses embedding-based memory with SQLite/FAISS or Qdrant stores, episodic and knowledge collections, and hybrid dense/sparse retrieval.
- **Sandboxed execution and verification.** Safe agent systems often isolate execution and verify outputs. Aidon runs work in sandboxed backends, verifies deliverables by code, and uses an optional model second opinion that is off by default.
- **Human-in-the-loop control.** Many agent frameworks use approval gates for risky actions. Aidon makes approval a first-class step: live actions require a decision card, and the gate fails closed on timeout.

This paper does not compare Aidon to a specific prior system using benchmark data. The snapshot provides architectural and capability evidence only.

## Method and Architecture

Aidon is organized around a goal-execution pipeline. The pinned snapshot describes the system as a locally configurable application with no central Aidon-hosted service. The user runs the app and WebUI on their own computer or server. Local model, memory, and sandbox options keep data on that machine, while optional remote services such as Modal, Fish Audio, Gmail, Slack, or search providers receive the data required for their features.

The source layout groups the system into major areas:

- `src/system/` — configuration, model client, CLI entry point, and runtime construction.
- `src/agentic/` — goal loop, planning, DAG construction, execution, verification, research, interview, learning, and governance.
- `src/capabilities/` — sandbox, tools, plugins, skills, search, voice, image, video, email, GitHub, browser automation, and related capabilities.
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control.
- `src/memory/` — memory stores, embeddings, knowledge base, experience, entity graph, retention, and redaction.
- `src/social/` — one-way social publishing and YouTube-related features.

The model stack described in the snapshot includes:

- **Muse Spark Open** from the Baseten API as the main agentic reasoning model for goal understanding, interviewing, plan and DAG construction, workflow recall and adaptation, repair, and verification.
- **Llama 3.2** served through local Ollama for lightweight front-end chat turns.
- **Clef 9B** for compact routing and ranking decisions, including intent routing and workflow selection.
- **EmbeddingGemma 2** for dense embeddings used by memory and retrieval.
- **Muse Image 1.0** for optional image generation and editing when a workflow requires it.
- **Muse Voice Transcribe** for speech-to-text input.
- **SAM** for segmentation, described for video editing.
- **Fish Audio** for text-to-speech output.

The model client layer provides a single interface over different model backends, including HTTP, native, and Meta Model API clients.

### 1. Goal intake and mode selection

A user gives Aidon a goal in plain language. The snapshot describes entry through chat, WhatsApp, Slack, or the command line. The WebUI is available at a local address, and the CLI can start a conversational chat or run a goal directly.

Aidon chooses a mode for the goal:

- **Plan mode** is the default.
- **Ask mode** performs a guided interview that turns chat answers into a verified spec.
- **Execute mode** runs straight through.
- An attached spec sheet can also provide the requirements.

The interface layer includes modules for WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control. The approval gate is part of the runtime construction, so the human decision point is available before live actions.

### 2. Interview and verified specification

In Ask mode, Aidon interviews the user in chat rather than only presenting cards. The interview process produces a verified specification. The specification model supports serialization, deserialization, verification, and Markdown spec-sheet parsing.

The interview runner can start from a message, load an attached spec sheet, prefill from previous context, save the spec, and record exchanges. The verified spec becomes the basis for planning, so the agent plans from structured requirements rather than only from the original free-form goal.

### 3. Research and memory recall

After intake, Aidon can perform research and recall. The snapshot describes real research as facts with sources, not model assertions.

The research component can fetch URLs and produce a research report with sources. It supports web search and YouTube-related features. The README states that facts are included only if a source excerpt contains them.

Memory recall is hybrid. The memory system uses embeddings and vector stores. SQLite with FAISS is preferred, with Qdrant as an alternative and plain SQLite as a fallback. The store layer supports dense vectors, sparse keyword vectors, hybrid ranking, retention ranking, and collection-based points.

Memory includes episodic and knowledge collections, conversation history, summaries, entity graph data, experience records, failure lessons, retention, and redaction. The goal loop can use memory context when planning, so past episodes and knowledge can inform the current goal.

### 4. DAG planning and workflow adaptation

Aidon plans the goal as a directed acyclic graph. The plan is not a loose list; it is a DAG of steps with dependencies, deliverables, and acceptance criteria.

The planning layer can:

- Build a plan from the goal, spec, research context, memory context, and skill context.
- Use failure lessons from prior runs.
- Research and replan when needed.
- Adapt saved workflows to a new goal instead of replaying them blindly.
- Compose or combine DAGs when appropriate.
- Validate the DAG, including strict validation.
- Convert the DAG into plan steps for execution.

The DAG model supports nodes with arguments, deliverables, dependencies, and assumptions. It can snapshot, add, remove, modify, reorder, relativize paths, validate, compute levels, and produce topological order. Saved experiences can be adapted to a new goal by mapping distinctive words, generalizing nodes, instantiating templates, and adapting tools and skills.

Eligible successful workflows are saved in a DAG library. The DAG store is file-based and supports listing, getting, saving, learning, and deleting DAGs. This supports the snapshot's claim that successful workflows can be recalled and adapted to similar goals.

### 5. Sandbox execution and code verification

Before live action, Aidon executes work in a sandbox. The snapshot describes execution backends including Modal Sandbox, Docker, subprocess, and a VM over SSH. The sandbox runs commands in an isolated workdir and can apply resource limits such as timeout, memory, CPU, file size, and network availability.

The DAG executor runs the plan with crash-resume checkpoints. It can execute nodes, record partial results, checkpoint node results, resume after interruption, and execute parallel workers when configured.

Execution uses sandbox tools and plugin tools. The tool registry provides the tools the loop executes directly. Plugins can add tools and skills. A plugin is a directory with a manifest and module files. Before adoption, a plugin is tested in the sandbox, scanned for unsafe patterns, and approved by a human. After approval, its tools are usable immediately in the current run and in later goals.

Verification is code-based. The verifier checks deliverables and criteria in the workdir. It can read deliverables, extract text from files, check budget and currency criteria, check requested shopping items, check exact content criteria, and verify the plan against deliverables and criteria.

An optional model second opinion is available but is off by default. Failed steps are repaired, with at most three attempts according to the README. The plan-run coordinator handles plan-wide validation, repair, and execution.

### 6. Human approval

After sandbox execution and verification, Aidon presents a human approval card before any live action. The approval gate asks for a decision with a kind, title, and body. The gate has a timeout and fails closed on timeout.

Approvals can be given through the interface, including replying approve or reject on WhatsApp or Slack. The approval step is the boundary between sandboxed, verified work and live execution.

### 7. Live execution and rollback

Only approved actions are executed live. The live phase executes what was approved, verifies the result, and rolls back on failure. This keeps the agent's autonomy within the owner's consent: the agent may plan and sandbox broadly, but live action requires approval.

### 8. Learning and persistence

After a run, Aidon persists what it learned. The learning phase includes:

- Persisting the DAG.
- Saving new skills.
- Recording episodic memory.
- Storing experience.
- Recording failure lessons.
- Updating the entity graph and knowledge base.
- Applying retention and pruning.
- Running an idle self-improvement cycle over the skill library.

The governor enforces file-based caps on calls, tokens, and learns, and it fails closed. This means learning is not unbounded: the system tracks usage and can limit further learning activity.

The snapshot states that the next similar goal can reuse and adapt the saved workflow, saving tokens and calls. This is a design goal described in the README and supported by the DAG store, experience, and adaptation modules.

### 9. Capability growth through tools and skills

Aidon can grow its own capabilities by creating tools and skills. The capability growth process is:

1. Draft a tool or skill.
2. Represent it as a plugin directory with a manifest and module files.
3. Test it in the sandbox.
4. Scan it for unsafe patterns.
5. Require human approval.
6. Adopt it into the plugin registry.
7. Make its tools usable in the current run and later goals.

Skills follow a lifecycle: candidate → validated → trusted. Only trusted skills enter plan prompts. The skill lifecycle store records success, failure, and learn events, and it supports governor checks.

The plugin system includes preflight checks, approval prompts, registry locking, adoption, and runtime dispatch. Plugin scanning checks for blocking types, size limits, naming rules, secret patterns, and capability policy. The plugin registry loads plugins, exposes tool names, tracks tool ownership, provides skill texts, and dispatches tool calls with context.

## Evaluation

The pinned snapshot supports a qualitative evaluation of what Aidon can do. It does not provide benchmark numbers, accuracy figures, latency measurements, throughput measurements, cost measurements, success rates, or comparative results against other systems. Therefore, this section describes observable capabilities from the snapshot only.

### Capabilities supported by the snapshot

Aidon can:

- Accept goals in natural language through chat, WhatsApp, Slack, or the command line.
- Run in Plan mode by default.
- Run Ask mode to interview the user and produce a verified spec.
- Accept an attached spec sheet.
- Run Execute mode straight through.
- Use a local WebUI and CLI.
- Use a model client abstraction over multiple model backends.
- Use Muse Spark Open for main agentic reasoning.
- Use Llama 3.2 through local Ollama for lightweight chat.
- Use Clef 9B for routing and ranking decisions.
- Use EmbeddingGemma 2 for embeddings.
- Use optional Muse Image 1.0, Muse Voice Transcribe, SAM, and Fish Audio features.
- Research URLs and produce source-backed research reports.
- Use web search and YouTube-related features.
- Recall episodic and knowledge memory using hybrid retrieval.
- Plan goals as DAGs with steps, dependencies, deliverables, and acceptance criteria.
- Adapt saved workflows to new goals.
- Save successful workflows in a file-based DAG library.
- Execute plans in sandboxed backends.
- Use Modal Sandbox, Docker, subprocess, or SSH-to-VM execution.
- Apply sandbox resource limits.
- Verify deliverables by code.
- Use an optional model verifier, off by default.
- Repair failed steps with bounded attempts.
- Require human approval before live action.
- Fail closed on approval timeout.
- Execute only approved live actions.
- Verify live results and roll back on failure.
- Persist DAGs, skills, memory, experience, and failure lessons.
- Create, test, scan, and adopt plugins.
- Track skills through candidate, validated, and trusted states.
- Use only trusted skills in plan prompts.
- Enforce governor caps on calls, tokens, and learns.
- Provide interface modules for WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control.

### What the snapshot does not measure

The snapshot does not provide:

- Benchmark scores.
- Task success rates.
- Accuracy percentages.
- Latency or speed measurements.
- Token cost measurements.
- Throughput measurements.
- Reliability measurements.
- Comparative results against other agent systems.
- User study results.
- Long-term learning curves.

Where the snapshot gives no measurement, this paper does not infer one.

## Limitations

Aidon is explicitly experimental. The README states that it was built during a 10-day hackathon and that not all planned agentic capabilities are implemented yet.

The snapshot identifies the following limitations and unbuilt future items:

- **No benchmark evidence in the snapshot.** The snapshot describes architecture and capabilities, but it does not provide quantitative evaluation.
- **Human approval is required for live action.** Aidon is not fully autonomous in the sense of acting live without consent. Consequential actions require approval.
- **Approval timeout fails closed.** If the human does not approve in time, the system does not proceed automatically.
- **Sandbox isolation is backend-dependent.** The sandbox can run in Modal, Docker, subprocess, or SSH-to-VM configurations. Isolation and resource limits depend on the selected backend and configuration.
- **Plugin adoption requires human approval.** New tools and skills are not automatically trusted. They must be tested, scanned, and approved.
- **Only trusted skills enter plan prompts.** Candidate and validated skills do not directly influence planning until they become trusted.
- **Model and service dependencies.** The system depends on configured models and services, including Muse Spark Open, Ollama, Clef, EmbeddingGemma 2, and optional image, voice, segmentation, and TTS providers.
- **Configuration and credentials are local.** Keys remain in the local Aidon configuration, outside the repository. Some integrations require their own local configuration or credentials.
- **No central hosted service.** The user must run the app and WebUI on their own computer or server.
- **Procedural 3D game-asset generation is not complete.** Cube, sphere, and cylinder primitives exist, but arbitrary game assets such as a crate, chair, or sword are not yet usable meshes.
- **Dedicated live toolset is not built as a subsystem.** Individual live tools exist, but a dedicated live toolset distinct from sandbox tools does not yet exist.
- **Stronger sandbox backend is a spike.** A Tier-2 backend behind the isolation seam is future work, with bubblewrap staying default until probes say otherwise.
- **Deterministic plan validation is not complete.** A canonical plan format plus a cross-file validator, so plan, ledger, and deliverables must agree by code before approval, is listed as future work.
- **Biological Simulation Layer is future research.** The fruit-fly connectome-inspired simulation layer, reinforcement learning with reward signals, adaptive neural processes, and emergent decision-making are listed as future ideas, not implemented capabilities.

## Conclusion

Aidon is an experimental autonomous agent for safe, verifiable goal execution. Its contribution is a complete goal-to-completion pipeline that combines natural-language intake, interview-based specification, source-backed research, memory recall, DAG planning, sandboxed execution, code verification, human approval, live execution with rollback, and persistent learning.

The system is designed to keep the human in the loop. It allows the agent to plan and experiment broadly in the sandbox, but it requires human approval before live action. It also allows the agent to grow its own capabilities through sandbox-tested, scanned, and approved tools and skills.

The snapshot presents Aidon as a research prototype, not as a benchmarked production system. Its value lies in the architecture: a locally configurable, approval-gated, DAG-based agent that can learn from successful workflows while keeping consequential actions under human control.

## References

1. Aidon README, pinned snapshot, commit 5ecbbdec, 2026-11-04.
2. Aidon source tree, `src/` layout with vendor/static excluded, pinned snapshot, commit 5ecbbdec, 2026-11-04.
3. Aidon core structure, v1 snapshot with signatures and no bodies, pinned snapshot, commit 5ecbbdec, 2026-11-04.
4. OppaAI/Aidon repository, https://github.com/OppaAI/Aidon.