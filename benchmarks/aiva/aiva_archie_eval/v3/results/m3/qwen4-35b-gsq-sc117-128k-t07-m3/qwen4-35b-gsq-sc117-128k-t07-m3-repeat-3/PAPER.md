# Aidon: A Human-Approved, Verifiable Goal-Execution Agent with Self-Extending Capabilities

## Abstract

Aidon is an experimental autonomous AI agent for safe, verifiable goal execution. A user states a goal in plain natural language — in the WebUI, on WhatsApp or Slack, or on the command line — and Aidon carries it through a fixed pipeline: mode selection, research and recall, planning, sandboxed execution, human approval, live execution, and learning. Plan mode is the default; Ask mode runs a guided interview that turns chat answers into a verified specification, and an attached spec sheet can supply requirements directly. Plans are represented as directed acyclic graphs of steps carrying dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. Work runs first in a sandbox (Modal, Docker, subprocess, or a VM over SSH) and is verified by code rather than by model assertion; only failed steps are repaired, at most three attempts. Every consequential action passes a single human decision card before it goes live, and that card fails closed on timeout. Successful workflows are persisted as DAGs and new tools and skills are adopted through a candidate → validated → trusted lifecycle, so later similar goals can reuse and adapt prior work. The system is built around a pluggable model client: a reasoning model drives agentic phases, a local chat model handles front-end conversation, and a decision model handles compact routing. Aidon was written from scratch during a ten-day hackathon and remains under active development.

## 1. Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or how to guide an AI through the necessary steps. Aidon was created to address that gap: the user expresses a goal in natural language, and the agent works out the workflow itself, planning, building the capabilities it needs, and validating its work while using as little time and tokens as possible.

Three properties distinguish Aidon from a plain prompt-and-act loop, and all three are stated design commitments in the repository:

1. **Verifiability.** Verification is done by code, not by the model's own opinion. The verifier reads deliverables from the working directory and checks acceptance criteria; an optional model second opinion exists but is off by default.
2. **Consent.** Autonomy never outruns the owner's consent. Every consequential action passes human review before it goes live, and the approval card fails closed on timeout.
3. **Accumulation.** Plans are DAGs, not loose lists. Eligible successful workflows are saved and can be recalled and adapted to similar goals, and tools and skills can be drafted, sandbox-tested, scanned, and adopted with human approval.

This paper describes Aidon as it exists at a pinned snapshot of the repository (commit `5ecbbdec`, 2026-11-04): the README, the `src/` layout, and the signatures of 24 flow-critical files. It is a systems description, not an empirical study; the snapshot contains no benchmark results, and none are reported here.

## 2. Related Work

Aidon sits among several broad approaches to autonomous agents, and it is best described by contrast with them.

- **Conversational assistants.** A chat assistant responds to prompts and relies on the user to decompose the task. Aidon takes the opposite stance: the user supplies a goal, and decomposition, capability acquisition, and validation are the agent's job. Aidon still keeps a conversational front end, but the conversation is an input channel to a goal pipeline rather than the product itself.
- **Tool-loop agents.** An agent that iterates over a fixed tool set with a model in the loop is a common design. Aidon's loop is similar in shape — the snapshot contains a `run_react(client, messages, tools)` function — but it is bounded by a plan structure (a DAG with deliverables and acceptance criteria), a sandbox-first execution policy, a repair budget, and a human approval gate before live effects.
- **Retrieval-augmented agents.** Aidon uses hybrid retrieval over past episodes and knowledge, with dense and optional learned sparse vectors, but it applies a stricter rule than typical retrieval augmentation: facts are admitted only when a source excerpt contains them. Research output is modelled as sources plus claims rather than as model assertions.
- **Skill- and plugin-learning agents.** Aidon does not treat its capability set as fixed. Tools can be drafted, tested in the sandbox, scanned for unsafe patterns, and adopted on human approval; skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Workflow-reuse agents.** Rather than replaying a saved workflow blindly, Aidon adapts it: saved DAGs are generalized and re-instantiated against a new goal, with tool and skill adaptation, and assumptions are checked against the difference between the old and new goal.

No prior systems are cited here; the comparison is deliberately general, because the snapshot does not include a literature review.

## 3. Method and Architecture

### 3.1 Deployment and configuration

Aidon has no central Aidon-hosted service. The application and WebUI run on the user's own computer or server; local model, memory, and sandbox options keep their data on that machine. Configuration is loaded from the environment and a `.env` file under the Aidon home (`Config.load`, `load_dotenv`, `default_home`, `ensure_home`, plus `workdir`, `library_dir`, and `ingest_path` accessors). A `_tool_posture()` helper reads the tool posture from configuration. Keys stay in local configuration, outside the repository.

The stack is split between Meta models and supporting services:

- **Reasoning:** Muse Spark Open via the Baseten API drives goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases may use a fast model tier.
- **Front-end chat:** Llama 3.2 served by local Ollama handles lightweight conversational turns; the model choice is configurable.
- **Decision routing:** Clef 9B handles compact routing and ranking decisions, including intent routing and workflow selection; the model ID is configurable and Modal serves the endpoint.
- **Images (optional):** Muse Image 1.0 generates and edits images and diagrams through the same API key and endpoint as the chat model, approval-gated and credit-aware, used as a tool rather than as the agent.
- **Speech:** Muse Voice Transcribe for speech-to-text; Fish Audio for text-to-speech.
- **Segmentation:** SAM via the Meta Model API Responses API, for video editing.
- **Embeddings:** EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch.

`ModelClient` is a single interface with several implementations: `HttpModelClient` (OpenAI-style, with `api_base`, `api_key`, `model`, `timeout`), `NativeModelClient` (endpoint, model, `think`, `num_ctx`), `MetaModelAPIClient` with a `client_for_config(config)` factory, and `FakeClient` for deterministic replies. `ChatResponse` parses both native and OpenAI-style tool calls and can build image-bearing messages.

Startup is shared between the CLI and the service path through `runtime.py`, which constructs the sandbox, the approval gate, the governor, the memory object (lazily, via `_LazyMemory`), the web researcher, and the deep researcher, and which determines whether network is available for the chosen execution backend.

### 3.2 Step 1 — Mode selection and intake

The user chooses a mode. **Plan mode** is the default. **Ask mode** runs a guided interview that produces a verified spec before planning. **Execute mode** runs straight through. An attached spec sheet can also provide the requirements directly.

The interview is conducted in chat, not in cards. `InterviewRunner` takes a client, home, memory, gate, conversation ID, and a maximum question count, and exposes `start_from_message(message, ask, approve, use_memory)`, `load_attached_spec(sheet_text, approve)`, `ensure_template`, `_save_spec`, `_prefill`, and `_record_exchange`. A `_goals_related(new_goal, prev_goal)` check governs whether prior context is reused. The specification itself is a `Spec` dataclass with `verify()`, `to_dict`/`from_dict`, and Markdown rendering (`spec_sheet`, `spec_sheet_md`), plus a parser for attached sheets (`parse_spec_sheet`) and budget parsing (`_parse_budget`). The result is an `InterviewResult`.

The same conversation works in chat, on WhatsApp or Slack, or on the command line.

### 3.3 Step 2 — Research and recall

Before planning, Aidon gathers evidence and memory. `Researcher` is constructed with a timeout, an allowlist, grants, parallel tools, a local-access flag, and a cache, and exposes `fetch(url)` and `research(question, urls, claims)`. Its output is a `ResearchReport` built from `Source` objects — facts with sources, not model assertions. Web search is served by Tavily or SearXNG when configured; YouTube search, metadata, and transcripts are available through the social group.

Recall is hybrid. `Memory` records short-term and episodic points, images, and summaries, and recalls over episodes and knowledge (`recall`, `recall_both`, `forget_search`, `prune`, `promote_to_ltm`). Stores are pluggable: `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore`, selected by `make_store`. Automatic selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS, then falls back to Qdrant, then plain SQLite; `AIDON_MEMORY_BACKEND` forces a backend. Ranking combines cosine similarity with reciprocal rank fusion over dense and sparse signals (`_cosine`, `_rrf`, `_hybrid_search`, `retention_rank`), with retention decay and grace protection in `retention.py`. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is not enabled.

### 3.4 Step 3 — Planning as a DAG

`PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)` produces the plan, informed by memory context (`_memory_context`, `_memory_query_variants`), failure lessons (`_failure_lessons_note`), and a capability triage note. `_research_and_replan(plan, goal, spec)` allows research to trigger replanning, bounded by `MAX_REPLANS`.

The plan is a DAG, not a loose list. `DAGNode` carries a node with dependencies, deliverable, and acceptance criteria; `DAG` supports `add`, `remove`, `modify`, `reorder`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, and `snapshot`. `route_executor(node)` selects how a node runs, and `relativize_paths` makes stored paths portable across runs. `dag_from_experience(experience)` reconstructs a DAG from a stored episode.

### 3.5 Step 4 — Sandboxed execution and code verification

Execution happens in a sandbox before anything is live. `Sandbox` is constructed with a workdir, timeout, memory, process count, file size, CPU seconds, backend, network flag, and `require_isolation`; it exposes `isolated()`, `run(command, env, input_text)`, `_apply_resource_limits`, and `_bwrap_argv`. Backends include Modal Sandbox, Docker, subprocess, Bubblewrap, and a VM over SSH. The docstring states the intent plainly: run a command in an isolated workdir, or say so loudly.

`ToolRegistry` holds the tools the loop executes directly, constructed with the workdir, sandbox, versioned-writes flag, and network availability, and exposing `call(name, args)` and `names()`. Paths are confined to the workdir (`_confined`).

Verification is code-based. `verify_plan(workdir, deliverables, criteria)` checks acceptance criteria via `check_criterion`, reading deliverables with `read_deliverable` and extracting text from PDF, office, and binary formats. Specialized criteria builders cover budget currency (`budget_currency_criteria`, `_ledger_total`, `_currency_cents`, `_currency_list`), requested shopping items, and requested exact content. An optional model second opinion (`verifier_model.py`, `_model_verifier_wanted`) is off by default.

`PlanRunMixin._execute_plan(goal, plan)` coordinates plan-wide validation, repair, and execution. Only failed steps are repaired, at most three attempts, bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`. `DAGExecutor` runs a DAG with crash-resume checkpoints (`_checkpoint_key`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`, `partial_results`) and supports `execute`, `execute_parallel(max_workers)`, and `resume`, with transient-failure detection (`_is_transient`) and a DAG fingerprint for identity.

Costs are capped. `Governor` maintains file-based caps on calls, tokens, and learns per conversation and fails closed; `budgets.py` and `recall_budget.py` bound recall and budget use.

### 3.6 Step 5 — Human approval

`ApprovalGate` is constructed with a decide callback, a timeout, and a policy, and exposes `ask(kind, title, body)` returning a `Decision`. One decision card is presented before any live action, and it fails closed on timeout. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. Pre-approval helpers (`preapproval.py`, `preapproval_gate.py`) and mode stops (`mode_stops.py`) sit alongside it in the interface group.

### 3.7 Step 6 — Live execution

Only what was approved is executed live. The live path verifies the result and rolls back on failure. Side-effecting tools are identified by `SIDE_EFFECT_TOOL_WORDS` and gated through `allowed_side_effect_tools`; `plan_is_reversible` informs how a plan may be undone. Run control (`run_control.py`), trace (`trace.py`), and finalization (`run_finalization.py`, `delivery_summary.py`, `result_delivery.py`) cover the remainder of the run.

### 3.8 Step 7 — Learning

Successful runs are persisted. `DagStore` is a file-based DAG library for the WebUI DAG editor, with `list_dags`, `get`, `save`, `learn`, and `delete`, and uses a goal-similarity threshold for matching. `adapt.py` adapts a saved workflow to a new goal instead of replaying it blindly: `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, and `adapt_experience`, using distinctive-word mapping between old and new goals. `DAG.adapt_dag`, `compose_dags`, and `combine_dags` support adaptation and composition, with `_assumption_holds` checking whether a stored assumption still applies.

Capability growth is separate. A tool plugin is a directory with a manifest and module files. `preflight_plugin` and `scan_plugin` test it in the sandbox first and scan for unsafe patterns (`BLOCKING_TYPES`, `SECRET_RE`, `NAME_RE`, size caps); `ask_plugin_approval` puts adoption in front of a human; `commit_plugin` adopts it, after which its tools are usable immediately in the current run and in every later goal. `PluginRegistry` exposes `load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `call`, `context_for`, and `adopt`. Skills follow a candidate → validated → trusted lifecycle tracked by `LifecycleStore` (`state`, `record_success`, `record_failure`, `record_learn`, `governor_check`), and only trusted skills enter plan prompts. `run_learn_cycle(home, sandbox, governor_check, max_per_day)` performs an idle self-improvement pass over the skill library, including consolidation and optional auto-retirement.

## 4. Evaluation

The snapshot supports a capability inventory and a set of structural claims. It contains **no measurements**, so no accuracy figures, latency numbers, or token counts are reported here.

**What the snapshot demonstrates structurally:**

- **A complete goal pipeline exists in code.** The entry point (`main.py` → `GoalRunner.run(goal, spec, research_report, live_actions)`) wires together intake, interview, research, planning, sandbox execution, verification, approval, live execution, and learning, with mixins for capability interview, plan execution, plan running, tool dispatch, run support, and run finalization.
- **Verification is executable, not rhetorical.** `verify.py` contains concrete readers for PDF, office, and binary deliverables, ledger totals, and currency arithmetic, and criterion builders for budgets, shopping items, and exact requested content.
- **The approval gate is fail-closed.** `ApprovalGate.ask` takes a timeout and a policy; the README states the card fails closed on timeout.
- **The sandbox reports isolation honestly.** `Sandbox.isolated()` and `require_isolation` allow the system to state loudly when it is not isolated, and resource limits (memory, processes, file size, CPU seconds) are applied.
- **Memory backends are selectable and fallback-ordered.** `make_store` plus the documented selection order (Qdrant preserved → SQLite+FAISS → Qdrant → SQLite) is a testable property of the configuration path.
- **A deterministic test path exists.** `FakeClient` provides a canned reply and is imported by the entry point, allowing runs without a live model.
- **Instrumentation modules exist.** `benchmark.py`, `eval.py`, `metrics.py`, `autonomy_metrics.py`, `trace.py`, `counting.py`, and `elapsed.py` are present in `src/agentic/`, but the snapshot contains no result artifacts from them.

**What the snapshot does not support:** any claim about success rate, wall-clock cost, token savings, or comparison against another agent. The README states that the implementation is still under development and that components continue to be tested as features are added. The demo video is listed as "coming soon," and the intro deck is a standalone HTML asset. The whole codebase was written between October 26 and November 4, 2026.

## 5. Limitations

- **Incomplete agentic coverage.** The README states that not all planned agentic capabilities are implemented yet, and the roadmap separates what is built from what is post-hackathon and not built or not demoed.
- **3D asset generation is primitive-only.** Cube, sphere, and cylinder primitives exist; a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet.
- **No dedicated live toolset.** Individual live tools exist (YouTube, webcam); a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet.
- **Sandbox backend is unsettled.** A stronger Tier-2 backend is a spike behind the isolation seam, with Bubblewrap remaining the default until probes say otherwise.
- **Plan validation is not deterministic.** A canonical plan format plus a cross-file validator — so that plan, ledger, and deliverables must agree by code before approval — is listed as future work rather than built.
- **The biological simulation layer is an idea.** Bio-inspired circuits, reinforcement learning with reward signals, adaptive neural processes, and the longer-term question of emergent behaviour are direction only; small parts of the first two future items exist.
- **No empirical evaluation.** As noted above, the snapshot contains no benchmark numbers, so the cost and reliability of the pipeline are unquantified here.
- **Optional integrations require their own credentials.** Tavily or SearXNG, YouTube Data API, Gmail API, Slack API, Playwright MCP, Fish Audio, and the 3D avatar viewer each need local configuration or credentials when used.
- **Data leaves the machine when the user chooses.** Selecting Modal sends the configured sandbox workdir for remote execution, and integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to their providers.

## 6. Conclusion

Aidon is a small, self-contained system that turns a natural-language goal into a verified result under human consent. Its contribution is architectural rather than empirical: a fixed seven-step pipeline in which plans are DAGs with deliverables and acceptance criteria, execution is sandbox-first and verified by code, repair is limited to failed steps within a small attempt budget, a single fail-closed approval card gates every consequential live action, and successful workflows plus human-approved tools and skills accumulate for reuse and adaptation. The system is deliberately local — no central Aidon-hosted service — and deliberately honest about isolation and about what it cannot yet do. At the pinned snapshot it is experimental, built in ten days, and unmeasured; the value it demonstrates is the shape of the control loop, not a score.

## 7. References

1. **Aidon repository.** `OppaAI/Aidon`, Apache-2.0, status experimental, start date October 26, 2026. Pinned snapshot: commit `5ecbbdec`, dated 2026-11-04. Source of the README, the `src/` layout, and the 24 flow-critical file signatures used throughout this paper.
2. **README (pinned snapshot).** Project description; the four hackathon capabilities (natural-language and interview input; tool and skill creation; human-in-the-loop decision; DAG generation of workflows); the seven-step pipeline; model and supporting-stack listings; quickstart commands; `src/` layout; and the post-hackathon future section.
3. **`docs/FEATURES.md`** — the four hackathon capabilities and Mermaid workflow diagrams (referenced by the README; not included in the snapshot).
4. **`docs/INSTALLATION.md`** — prerequisites, setup, and launch (referenced; not included in the snapshot).
5. **`docs/CONFIGURATION.md`** — models, `.env`, and the Aidon home (referenced; not included in the snapshot).
6. **`docs/USAGE.md`** — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP (referenced; not included in the snapshot).
7. **`docs/SECURITY.md`** — trust boundaries and safe operation (referenced; not included in the snapshot).
8. **`docs/ARCHITECTURE.md`** — run order, components, storage, and security boundaries (referenced; not included in the snapshot).
9. **`docs/ROADMAP.md`** — what is built, what is not built yet, and what is post-hackathon, not built, not demoed (referenced; not included in the snapshot).
10. **Source tree, `src/` (vendor and static excluded).** Grouped layout: `src/system/` (config, model client, entry point), `src/memory/` (stores, embeddings, entity graph, KB, experience, redaction), `src/agentic/` (goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research), `src/interface/` (WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control), `src/capabilities/` (sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video), `src/social/` (one-way publishing, YouTube), plus `docker/` and `compose.yaml`.
11. **Flow-critical signatures (pinned snapshot).** `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, `src/interface/approval.py`.
12. **DeepWiki documentation index for the repository** (linked from the README as the place to read Aidon documents).