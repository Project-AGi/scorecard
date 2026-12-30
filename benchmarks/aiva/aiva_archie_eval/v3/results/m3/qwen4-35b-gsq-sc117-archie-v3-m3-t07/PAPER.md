# Aidon: A Human-Approved, Verifiable Agent for Natural-Language Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent, written from scratch during a ten-day hackathon, that accepts a single goal in plain language and carries it through research, planning, sandboxed execution, verification, human approval, live execution, and learning. The goal may arrive in a local web interface, a command-line chat, WhatsApp, or Slack. Plan mode is the default; Ask mode runs a guided interview that converts chat answers into a verified specification, an attached specification sheet can supply requirements directly, and Execute mode runs straight through. Aidon then researches over the web and YouTube and recalls past episodes and knowledge from a local memory store, plans the work as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria, and executes that plan in an isolated sandbox with code-based verification. Only failed steps are repaired, with at most three attempts. Every consequential action passes through one human decision card before anything goes live, and that card fails closed on timeout. After a successful run, the DAG and any newly adopted tools or skills are persisted so that similar future goals can be recalled and adapted rather than re-planned. This paper describes the architecture and the goal-execution pipeline as they appear in a pinned snapshot of the repository, and states plainly what the snapshot does and does not support claiming. The snapshot contains no benchmark numbers, accuracy figures, or latency measurements.

## 1. Introduction

A large class of would-be users can describe an outcome they want but cannot reliably express it as a sequence of prompts and tool calls. Aidon's stated motivation is exactly this gap: many people want to use AI to accomplish complex tasks without knowing how to write effective prompts or guide an AI through the necessary steps, so the agent should work out the workflow itself while using as little time and as few tokens as possible.

The project is submitted to the Meta Global AI Developer Hackathon, and its README frames four capabilities: natural-language and interview-based goal intake, self-generated tools and skills, human-in-the-loop decision authority, and DAG representation of workflows after successful runs. Beyond describing these capabilities, this paper documents the ordering of the pipeline in which they sit, and separates what the code snapshot shows structurally from what can honestly be claimed as an evaluated result.

The contribution here is architectural and descriptive rather than empirical: a single pipeline in which intake, retrieval, planning, isolated execution, verification, approval, live execution, and persistence are chained, with the human decision point placed before any live action and with repair scoped to failed steps only.

## 2. Related Work

The snapshot positions Aidon against several broad, generic approaches to autonomous agents rather than against any single named system.

ReAct-style tool loops are the most common shape: a model alternates between reasoning and tool calls until it decides to stop. Aidon contains such a loop (`run_react` in `src/agentic/loop.py`) and a model-client interface designed so that "one interface, any model behind it," but the headline pipeline is not a bare tool loop: it inserts an explicit plan object, an isolated execution stage, a code-based verifier, and a human approval gate between the model and the world.

Planner-executor designs separate a plan from its execution. Aidon's plan is a graph rather than a list, with dependencies, deliverables, and acceptance criteria per step, and it supports topological ordering, level computation, strict validation, and crash-resume checkpoints. Workflow reuse is a further step in the same direction: eligible successful runs are stored as DAGs and later adapted to new goals, with word-level substitution and template instantiation rather than blind replay.

Sandboxed code-execution agents run generated code in a container or remote environment. Aidon's sandbox exposes explicit resource limits and reports whether isolation is actually in force, and it supports several backends: a remote Modal sandbox, Docker, plain subprocess, Bubblewrap, and an SSH target on a VM the owner already operates.

Retrieval-augmented agents ground output in retrieved documents and use vector memory for long-term recall. Aidon's research stage is explicitly restricted: facts are admitted only when a source excerpt contains them, with an allowlist, grants, and a cache. Its memory layer is local-first, with SQLite plus optional FAISS dense indexes and a Qdrant alternative, hybrid dense and sparse ranking, and retention-based pruning.

Human-in-the-loop designs place a person before irreversible actions. Aidon collapses this into one decision card per consequential action, fails closed on timeout, and accepts approval or rejection by replying in WhatsApp or Slack.

Self-extending agent frameworks let an agent acquire new tools. Aidon's acquisition path is deliberately gated: a plugin is a directory with a manifest and module files, it is tested in the sandbox, scanned for unsafe patterns, adopted only on human approval, and skills move through a candidate → validated → trusted lifecycle with only trusted skills entering plan prompts.

No other system is described in this paper; the comparison above is to generic design patterns visible in or around the snapshot.

## 3. Method and Architecture

### 3.1 Layout

Code lives under `src/`, grouped rather than flat: `src/system/` (configuration, model client, entry point), `src/memory/` (stores, embeddings, application records, entity graph, knowledge base, experience, redaction), `src/agentic/` (goal loop, DAG, adaptation, swarm, interview, validation, budgets, trace, research), `src/interface/` (web UI, messaging, v1 API, MCP, triggers, scheduler, approval, run control), and `src/capabilities/` (sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video). `src/social/` holds one-way social publishing plus YouTube search, metadata, and transcripts. A `docker/` directory and a single `compose.yaml` with standard, development, desktop, and clean-home profiles complete the tree.

### 3.2 Configuration and runtime construction

`Config` is loaded from the environment and a `.env` file under the Aidon home, with helpers for the home directory, working directory, library directory, ingest path, home creation, and a tool-posture setting. `src/system/runtime.py` builds the run's collaborators: the sandbox, the approval gate (a CLI gate and a scheduled gate), lazy memory, the governor, a web researcher, a deep researcher, and a network-availability check that takes the execution backend and the sandbox. The entry point `main(argv)` in `src/system/main.py` builds a parser, can start the web UI, or constructs a `GoalRunner` and reports run statistics; a `FakeClient` returning a fixed reply exists for deterministic use.

Models are reached through `ModelClient`, which offers `chat`, `chat_stream`, and `chat_response`, plus message, tool-call, and response types with token estimation and image-message helpers. Concrete clients include an HTTP client, a native-client implementation with thinking and context-size knobs used for local Ollama serving, a Meta Model API client, and the fake client. In the documented setup, Muse Spark Open served through Baseten is the agentic reasoning model, Llama 3.2 served locally by Ollama handles lightweight conversational turns, Clef 9B served on Modal handles compact routing and ranking decisions such as intent routing and workflow selection, Muse Image 1.0 is used as an optional tool, Muse Voice Transcribe handles speech-to-text, SAM handles segmentation, Fish Audio provides text-to-speech, and EmbeddingGemma 2 produces embeddings locally through Sentence Transformers and PyTorch.

### 3.3 Step 1 — Mode selection and intake

The user states a goal in plain language from chat, WhatsApp, Slack, or the command line. Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified specification; an attached specification sheet can supply the requirements directly; Execute mode runs straight through.

`InterviewRunner` holds the client, home, memory, gate, conversation id, and a question budget. `start_from_message` begins from a user message with flags for ask, approve, and memory use, and returns an `InterviewResult`. `ensure_template` writes out the specification template, `_save_spec` persists the specification, `load_attached_spec` parses an attached sheet, `_prefill` carries forward a previous specification, and `_record_exchange` logs each turn. `_goals_related` compares a new goal against a previous one. The `Spec` type carries `verify`, dictionary conversion, Markdown sheet rendering, and budget parsing, with a placeholder set and sheet template; `parse_spec_sheet` reads a sheet back into a specification.

### 3.4 Step 2 — Research and recall

`Researcher` is constructed with a timeout, an allowlist, grants, parallel-tool support, a local-access flag, and a cache. `fetch` retrieves a URL and `research` takes a question, URLs, and claims, producing a `ResearchReport` of `Source`-backed items. The stated rule is that facts are admitted only when a source excerpt contains them, so the report carries sources rather than model assertions. Web search is served by Tavily or SearXNG when configured, and YouTube search, metadata, and transcripts are available through the social modules. Deep research is constructed separately and has its own allow-list and cache modules.

Recall runs in parallel with research. `Memory` records short-term and episodic points, images, and summaries, and `recall_both` queries episodic and knowledge collections in one call with separate limits. `recall` accepts a graph flag, tying recall to the entity graph. Backing stores include in-memory, SQLite, SQLite-with-FAISS, and Qdrant implementations, with cosine similarity, keyword sparse vectors, reciprocal-rank fusion, and retention-ranked results; backend selection preserves an existing or configured Qdrant store, otherwise prefers SQLite plus FAISS, then falls back to Qdrant and then plain SQLite, with `AIDON_MEMORY_BACKEND` able to force a choice. Optional FastEmbed or SPLADE adds learned sparse retrieval, and keyword vectors are used when it is not enabled. Planning-side helpers build memory query variants and assemble memory context, and failure lessons are surfaced as a note at planning time.

### 3.5 Step 3 — Planning as a DAG

`PlanningMixin._plan` takes the goal, failure context, specification, research context, full skill text, and a triage note, and produces the plan. Plans are represented as directed acyclic graphs of steps carrying dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. `DAG` supports snapshot, add, remove, modify, reorder, path relativization, validation in both normal and strict form, topological ordering, conversion to plan steps, level computation, reconstruction from stored experience, and composition or combination of multiple DAGs. `route_executor` assigns a node to an executor. Compact routing and ranking decisions are handled by Clef-side modules; `MAX_REPLANS` bounds research-driven replanning, and `_research_and_replan` revisits a plan after new findings.

### 3.6 Step 4 — Sandbox execution, verification, and repair

`Sandbox` is constructed with a working directory, timeout, memory, process count, file size, CPU seconds, backend, network permission, and an isolation requirement. `isolated` reports whether isolation is actually in force, `run` executes a command with environment and input, and resource limits and Bubblewrap argument construction are applied internally. Supported backends are a Modal sandbox, Docker, subprocess, Bubblewrap, and an SSH target on the owner's own VM.

`ToolRegistry` exposes the tools the loop executes directly, with path confinement, versioned writes, and awareness of whether the network is available. `PlanRunMixin._execute_plan` coordinates plan-wide validation, repair, and execution. `DAGExecutor` runs a DAG with hash-based per-node checkpoints, a DAG fingerprint, identity checks, transient-error detection, sequential or parallel execution with a resolved worker count, resume, and partial results.

Verification is code-based. `verify_plan` takes the working directory, deliverables, and criteria; `read_deliverable` reads a deliverable, with text extraction for PDF, office documents, and binary files; `check_criterion` evaluates a criterion; and purpose-built checks cover budget totals and currency, requested shopping items, and requested exact content. An optional model verifier can add a second opinion and is off by default. Repair is scoped to failed steps only, with at most three attempts; `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` bound the loop.

### 3.7 Step 5 — Human approval

`ApprovalGate` is constructed with a decision callback, a timeout, and a policy, and `ask` presents a kind, title, and body, returning a `Decision`. Exactly one decision card is presented before any live action. The card fails closed on timeout, and approval or rejection can also be given by replying in WhatsApp or Slack.

### 3.8 Step 6 — Live execution

Live execution runs only what was approved, verifies the result, and rolls back on failure. Whether a plan is reversible is a property evaluated from the plan itself, and side-effecting tools are identified by a word list and constrained by an allow-list of permitted side-effect tools.

### 3.9 Step 7 — Learning

`DagStore` is a file-based DAG library backing the web UI editor, with listing, retrieval, save, learn, and delete. `dag_from_experience` reconstructs a DAG from a stored run, `adapt_experience` and the adaptation module generalize nodes, instantiate templates against a new goal, map words between old and new goals, substitute inside arguments, and adapt tools and skills, with a similarity threshold governing eligibility. `run_learn_cycle` performs an idle improvement pass over the skill library, consolidating skills with optional auto-retirement under a governor check and a per-day cap.

Tool and skill acquisition is gated. `preflight_plugin` produces a `Preflight` with findings from scanning and the adoption gate; `ask_plugin_approval` puts the decision to the human; `commit_plugin` commits under a lock after testing evidence. Scanning uses blocking type sets, a name pattern, a secret pattern, a capability policy, a size cap, and a tree hash. `PluginRegistry` loads plugins at startup, reports tool names and owners, exposes skill texts, filters to trusted skill stems, and dispatches calls. `LifecycleStore` tracks per-name state and records successes, failures, and learns, with its own governor check. A newly adopted plugin is usable immediately in the current run and in every later goal, and only trusted skills enter plan prompts.

Budgets and caps are enforced by a file-based `Governor` with maximum calls, tokens, and learns, checked and recorded per conversation, failing closed.

## 4. Evaluation

This section reports what the snapshot supports. The snapshot ships no benchmark numbers, accuracy figures, or timing measurements, and none are invented here.

What the snapshot demonstrates structurally is a complete, wired pipeline: intake from four surfaces, a default plan mode with an interview alternative and an attached-spec alternative, source-backed research, hybrid recall over local memory, DAG planning with validation, isolated execution across several backends, code-based verification of deliverables against criteria, a single fail-closed human approval card, live execution with rollback, and persistence of DAGs and skills for later reuse. The repository is configured to run from a setup script, a launch script, a web UI on `127.0.0.1:8765`, a conversational command-line mode, or a direct goal invocation, and the README includes a worked example goal.

Measurement-related modules exist in the tree — benchmark, evaluation, metrics, autonomy metrics, counting, trace, and elapsed-time modules — but the snapshot exposes only signatures, so no results can be quoted from them. The README states that all code was written during a ten-day hackathon and that the implementation is still under development, with components continuing to be tested as features are added. It also states that not all planned agentic capabilities are implemented yet. A three-minute demo is listed on YouTube as "coming soon," and an intro deck is referenced in the repository. The project status is marked experimental.

Two qualitative properties are worth stating because they are design commitments visible in the code rather than measured results: verification is by code, with an optional model second opinion that is off by default, and repair is restricted to failed steps under a three-attempt cap.

## 5. Limitations

The most important limitation is stated by the project itself: Aidon is experimental, built in ten days, and not all planned agentic capabilities are implemented.

The roadmap section lists items that are ideas only and not in the repository. Procedural 3D game-asset generation is limited to cube, sphere, and cylinder primitives, so a request for an arbitrary crate, chair, or sword yields no usable mesh. A dedicated live toolset as a subsystem distinct from sandbox tools does not exist, although individual live tools do. A stronger sandbox backend is a spike: a Tier-2 backend sits behind the isolation seam while Bubblewrap remains the default until probes say otherwise. Deterministic plan validation is not built; a canonical plan format and a cross-file validator that forces plan, ledger, and deliverables to agree by code before approval remain future work. A Biological Simulation Layer with a fruit-fly connectome is a long-term open question rather than an implemented feature.

Several operational limits follow from the design. The approval card fails closed on timeout, so an unattended run stalls rather than proceeding. Repair is capped at three attempts and replanning is bounded, so a persistently failing step ends the run. Research is deliberately narrow: facts require a source excerpt, and an allowlist and grants constrain fetching, which limits coverage. Verification is code-based and therefore only as strong as the criteria it is given; the model verifier that could add judgment is off by default. Memory backend selection is heuristic, preserving or preferring configured options and falling back through Qdrant to plain SQLite. Optional integrations such as Tavily or SearXNG, the YouTube Data API, Gmail, Slack, Fish Audio, and Playwright MCP each require their own local configuration or credentials, and choosing Modal sends the configured sandbox working directory to Modal; integrations send the data their feature requires to their providers. There is no central Aidon-hosted service, so the application, memory, and sandbox all live on the owner's own machine or server.

Finally, this paper is grounded in a snapshot of signatures and documentation. Bodies are not visible, so internal behavior is inferred from names, parameters, and the README rather than from implementation reading.

## 6. Conclusion

Aidon is a small, self-contained agent that takes one natural-language goal and runs it through a fixed, ordered pipeline: choose a mode, research and recall, plan as a DAG, execute in a sandbox with code-based verification and bounded repair, ask one human to approve, execute only what was approved with rollback, and persist the DAG and any new skills so similar goals can be adapted. Its distinguishing commitments are that autonomy never outruns the owner's consent, that nothing unproven goes live, and that the agent should work out its own workflow while spending as little time and as few tokens as possible. The system is honest about its own maturity: it is experimental, it was built in ten days, several planned capabilities are not implemented, and the snapshot offers no measured results.

## 7. References

1. Aidon repository, `OppaAI/Aidon`, commit `5ecbbdec`, pinned snapshot dated 2026-11-04. Source tree under `src/`, `docker/`, and `compose.yaml`; Apache-2.0 license; status marked experimental; start date October 26, 2026.
2. `README.md` — project description, the four hackathon capabilities, the seven-step core loop, quickstart commands, model list, supporting stack, layout summary, post-hackathon future list, and the note that not all planned agentic capabilities are implemented.
3. `docs/FEATURES.md` — the four hackathon capabilities and Mermaid workflow diagrams (referenced in the README; not included in this snapshot).
4. `docs/INSTALLATION.md` — prerequisites, setup, and launch (referenced; not included in this snapshot).
5. `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home (referenced; not included in this snapshot).
6. `docs/USAGE.md` — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP (referenced; not included in this snapshot).
7. `docs/SECURITY.md` — trust boundaries and safe operation (referenced; not included in this snapshot).
8. `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries (referenced; not included in this snapshot).
9. `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon, not built and not demoed (referenced; not included in this snapshot).
10. `demo/assets/index.html` — standalone Aidon intro deck; the YouTube demo is listed as coming soon.
11. Pinned signature snapshot supplied with this prompt — imports, classes, and function signatures for 24 flow-critical files, including `src/system/main.py`, `src/system/config.py`, `src/system/runtime.py`, `src/system/model_client.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.