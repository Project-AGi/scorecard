# Aidon: A Human-Approved, Verifiable Goal-Execution Agent with Learned Workflow Graphs

## Abstract

Aidon is an experimental, self-hosted autonomous agent that takes a single goal in plain natural language and carries it through research, planning, sandboxed execution, code-based verification, human approval, and learning. The user states a goal in chat, on WhatsApp or Slack, or on the command line. Aidon then chooses a working mode: a default Plan mode, an Ask mode that runs a guided interview and reduces the conversation to a verified specification, or a straight Execute pass when the user supplies a spec sheet. Research is performed with source excerpts rather than model assertion, and past episodes and knowledge are recalled through a hybrid dense-plus-sparse vector store. The plan is built as a directed acyclic graph of steps carrying dependencies, deliverables, and acceptance criteria. Work runs in an isolated sandbox (Modal, Docker, bubblewrap, subprocess, or a remote VM over SSH), is verified by code against each step's criteria, and only failed steps are repaired, bounded by a small attempt budget. Before any consequential action goes live, a single decision card is presented to a human and fails closed on timeout. Approved work executes with verification and rollback, and successful workflows and newly adopted skills are persisted so that similar future goals reuse and adapt them. This paper describes the system as it appears in a pinned snapshot of the repository: its architecture, its end-to-end goal-execution pipeline, what the snapshot substantiates, and its limits. No benchmark numbers are reported, because the snapshot contains none.

## 1. Introduction

A large share of people who want to use AI to finish a nontrivial task do not know how to write the prompts, or how to decompose the task into the steps an agent would need. Aidon's stated premise is that the agent, not the user, should own that decomposition: the user expresses an outcome, and the system works out the workflow, builds whatever capabilities it lacks, and validates its own work while spending as little time and as few tokens as it can.

That premise raises three problems that Aidon addresses directly. First, underspecified goals: a one-line request rarely contains the constraints that determine whether a result is acceptable. Aidon's answer is an interview path that converges on a machine-checked specification before planning. Second, silent failure: an agent that claims success is not the same as an agent that can show success. Aidon's answer is verification by code against per-deliverable acceptance criteria, with an optional model second opinion that is off by default. Third, unbounded autonomy: an agent that acts on every inference will eventually act wrongly in a way the owner never consented to. Aidon's answer is a human approval gate placed before live action, fail-closed on timeout, plus verification and rollback after it.

A fourth property distinguishes Aidon from a stateless agent loop: memory of workflows. Plans are represented as DAGs, eligible successful workflows are saved, and a saved workflow can be recalled and adapted to a similar new goal instead of being replayed blindly. Together with a lifecycle for self-authored tools and skills, this gives Aidon a mechanism for growing its own capability surface over time.

The contributions claimed here are architectural and descriptive, not empirical. The snapshot of the codebase (commit `5ecbbdec`, dated 2026-11-04) substantiates a complete, ordered goal-execution pipeline with explicit human-approval and code-verification seams, a multi-backend sandbox, a pluggable hybrid memory stack, and a workflow/skill learning path. It does not contain measurements. This paper therefore reports what the system is and how it is wired, and is explicit wherever the evidence stops.

## 2. Related Work

The surrounding landscape of autonomous agents is broad and moves quickly, so this section is deliberately general and cites no specific papers, since the snapshot does not.

Single-loop tool-calling agents are the most common shape: a model, a tool registry, and a repeat-until-done loop. Aidon contains such a loop (`run_react` in `src/agentic/loop.py`) but does not stop there; the loop is one component of a longer pipeline with planning, verification, approval, and learning stages around it.

Prompt-chaining and workflow-engine frameworks typically fix the workflow in advance, in code or configuration, and treat the model as a step executor. Aidon inverts this at runtime: the workflow is a data structure (a DAG) produced by the agent for the specific goal, and it can be edited — nodes added, removed, modified, reordered — through methods on the DAG class.

Retrieval-augmented generation supplies external facts to a model. Aidon's research path is narrower by design: it maintains an allowlist, grants, and a cache, and the README states that facts are admitted only when a source excerpt contains them. Memory in Aidon is not only external retrieval; it also stores conversation state, episodic records, and knowledge, with promotion from episodic to long-term storage.

Self-improving and skill-learning agents accumulate reusable procedures. Aidon's analogue is a plugin and skill subsystem with a candidate → validated → trusted lifecycle, sandbox preflight testing, static scanning for unsafe patterns, and adoption only on human approval, with only trusted skills admitted into plan prompts.

Human-in-the-loop designs range from per-action confirmation to fully autonomous operation. Aidon takes a middle position: one decision card before anything consequential goes live, with the card failing closed if the human does not answer, and with approval also expressible as a reply in a messaging channel.

Finally, sandbox isolation is usually treated as an infrastructure detail. Aidon exposes isolation as a first-class, configurable property of its execution layer, with resource limits and multiple backends.

## 3. Method: Architecture

Aidon is a Python 3.12+ application organized into grouped packages under `src/`: `system` (configuration, model clients, entry point), `agentic` (goal loop, DAG, planning, verification), `memory`, `interface` (WebUI, messaging, API, MCP, triggers, approval, run control), `capabilities` (sandbox, tools, plugins, search, voice, media), and `social` (publishing and YouTube). There are no modules at the top level of `src/`. The whole system runs on the user's own machine or server; there is no central Aidon-hosted service.

### 3.1 Configuration and runtime construction

`Config` (`src/system/config.py`) loads from the environment and a `.env` file under the Aidon home, exposes a workdir, a library directory, an ingest path, and a tool-posture setting, and creates the home directory on demand. `src/system/runtime.py` holds the construction helpers shared by CLI and service startup: it builds the approval gate (`_cli_gate`, `_scheduled_gate`), the memory object behind a lazy wrapper (`_LazyMemory`), the per-conversation governor (`_make_governor`), the web researcher (`_make_web_researcher`, `make_deep_researcher`), the sandbox or workspace (`_run_sandbox`, `_run_workspace`), and decides whether network is available for the chosen execution backend (`_network_available`).

Model access is mediated by a single client interface (`src/system/model_client.py`). `Message`, `ToolCall`, and `ChatResponse` define the transport types; `ChatResponse` parses both native and OpenAI-style tool calls and can construct image-bearing messages. `ModelClient` declares `chat`, `chat_stream`, and `chat_response`; `HttpModelClient`, `NativeModelClient`, and `MetaModelAPIClient` implement it against different endpoints, and `FakeClient` implements it for tests and demos. `client_for_config` selects the implementation from configuration. This is the seam that lets Aidon run a local front-end chat model, a remote agentic reasoning model, and other provider models behind one call signature.

### 3.2 Entry point and mode selection

`main(argv)` in `src/system/main.py` parses arguments (`cli_parser.build_parser`), optionally starts the WebUI (`cli_webui.run_webui`), and otherwise constructs a `GoalRunner` from `src/agentic/loop.py` and runs it. The documented invocations are `python -m src.system.main goal "..."` and `./launch.sh goal "..."`; the WebUI is served at `http://127.0.0.1:8765/`, and `./launch.sh --cli` starts a conversational command-line chat.

A goal entering the system is routed into one of three modes. Plan mode is the default. Ask mode runs a guided interview that produces a verified specification before planning. Execute mode runs straight through, either from a user-supplied spec sheet or from a goal that is already concrete. An attached spec sheet can also supply requirements to the other modes.

### 3.3 Interview and specification

`InterviewRunner` (`src/agentic/interview.py`) turns conversation into a specification. `start_from_message` begins from a user message with flags for ask mode, approval, and memory use; `load_attached_spec` ingests an attached sheet; `_prefill` seeds a spec from a previous one; `_save_spec` persists it; `_record_exchange` logs the dialogue. A module-level template and a placeholder set define the fields the interview must fill, and `_goals_related` compares a new goal against a previous one.

The specification itself is a dataclass in `src/agentic/spec.py` with `verify`, `to_dict`, and `from_dict`, plus renderers `spec_sheet` and `spec_sheet_md` and a parser `parse_spec_sheet` with a budget-parsing helper. Verification is what makes the interview's output more than a transcript: the spec must satisfy its own checks before it feeds planning. `InterviewResult` carries the outcome.

### 3.4 Research and recall

Research is performed by `Researcher` (`src/agentic/research.py`), constructed with a timeout, an allowlist, grants, parallel-tool settings, a local-access flag, and a cache. `fetch` retrieves a URL through a redirect-controlling opener; `research(question, urls, claims)` produces a `ResearchReport` composed of `Source` objects, each serializable to a dictionary. HTML is stripped through the memory package's helper. The design intent, stated in the module's own docstring and in the README, is that facts require a source excerpt rather than model assertion.

Recall runs over Aidon's memory. `Memory` (`src/memory/memory.py`) records short-term conversational state (`record_stm`), episodic records (`record_episodic`), free-form memory (`remember`), and images with descriptions (`record_image`), and recalls through `recall`, `recall_both` (episodic and knowledge together), and `forget_search`, with `promote_to_ltm` moving episodic points into long-term storage and `prune` applying retention. Conversation state is exposed through `conversation_history` and `conversation_context`.

Storage is pluggable. `src/memory/stores.py` defines `Point` and `Hit` and four backends — `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore` — behind `make_store`. Ranking is hybrid: dense cosine similarity combined with sparse retrieval through reciprocal rank fusion (`_cosine`, `_rrf`, `_hybrid_search`), with learned sparse vectors when FastEmbed/SPLADE is enabled and keyword vectors otherwise. The README describes automatic backend selection that preserves a configured Qdrant store, otherwise prefers SQLite+FAISS and falls back to Qdrant and then plain SQLite, with `AIDON_MEMORY_BACKEND` available to force a choice. Embeddings come from Google EmbeddingGemma 2 loaded locally through Sentence Transformers and PyTorch.

### 3.5 Planning as a DAG

Planning lives in `PlanningMixin` (`src/agentic/planning.py`). `_plan` takes the goal, an optional failure context, the verified spec, research context, the text of trusted skills, and a triage note, and returns a plan; `_memory_context` and `_memory_query_variants` supply recalled context; `_failure_lessons_note` injects lessons from prior failures; `_research_and_replan` revises a plan after research; `_fallback_image_edit_plan` provides a default plan for image-editing goals. A re-planning bound is exposed as `MAX_REPLANS`.

The plan structure is a DAG (`src/agentic/dag.py`). `DAGNode` serializes and deserializes; `DAG` supports `add`, `remove`, `modify`, `reorder`, `snapshot`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, and `compute_levels`, and can relativize paths to a run directory. Per the README, nodes carry steps, dependencies, deliverables, and acceptance criteria, so that the system knows what depends on what and what "done" means for each step. `route_executor` associates a node with an executor, and `dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags` connect DAGs to stored experience.

### 3.6 Sandboxed execution

`Sandbox` (`src/capabilities/sandbox.py`) runs a command in an isolated workdir under configurable timeout, memory, process, file-size, and CPU-second limits, with a backend selector, a network flag, and an isolation requirement. `_apply_resource_limits` and `_bwrap_argv` implement bubblewrap-style isolation; `_interpreter_exposes` inspects the interpreter environment. `SandboxResult.ok` reports the outcome. The README lists Modal Sandbox, Docker, subprocess, and a VM over SSH as the execution options.

`ToolRegistry` (`src/capabilities/tools.py`) is described in its own docstring as the only tools the loop executes directly. It is constructed with a workdir, the sandbox, a versioned-writes flag, and a network-availability flag, and exposes `call` and `names`, with a confinement check against the workdir.

Execution of a DAG is handled by `DAGExecutor` (`src/agentic/dag_executor.py`). It maintains per-node checkpoints keyed by node and by a fingerprint of the whole DAG (`_dag_fingerprint`, `_ensure_identity`), supports `execute`, `execute_parallel` with resolved worker counts, `resume` after a crash, `partial_results`, and clearing of checkpoints. Transient failures are distinguished from real ones by `_is_transient`.

### 3.7 Verification and repair

Verification is code, not assertion. `verify_plan(workdir, deliverables, criteria)` in `src/agentic/verify.py` checks each criterion by `check_criterion`, reading deliverables through `read_deliverable`, which extracts text from PDF, office documents, and binary files as needed. Specialized criteria builders cover budget totals (`budget_currency_criteria`, with ledger totals and currency-to-cents conversion), requested shopping items, and requested exact content. An optional model verifier exists as a second opinion and is off by default, and a critic mode is resolved separately.

`PlanRunMixin._execute_plan` (`src/agentic/plan_run.py`) coordinates plan-wide validation, repair, and execution, consulting the approval gate's `Decision` and the verifier helpers above. Repair is scoped: only failed steps are re-attempted, and the README states the bound as at most three attempts; the code exposes `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` in `src/agentic/run_types.py`. `plan_is_reversible` classifies a plan for rollback purposes, and side-effecting tools are identified by `SIDE_EFFECT_TOOL_WORDS`.

### 3.8 Human approval

`ApprovalGate` (`src/interface/approval.py`) is the seam where the human decides. It is constructed with a decision callback, a timeout, and a policy, and `ask(kind, title, body)` presents one decision card and returns a `Decision`. The README states that the card fails closed on timeout, that approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack, and that nothing unproven goes live: work runs in the sandbox first and is verified by code before approval is sought. The runtime constructs the concrete gate through `_cli_gate` or `_scheduled_gate`, and the interface package additionally contains pre-approval modules (`preapproval.py`, `preapproval_gate.py`, `mode_stops.py`).

### 3.9 Live execution

After approval, only the approved actions execute. `GoalRunner.run` accepts `live_actions` alongside the goal, spec, and research report, and the README describes this stage as executing only what was approved, verifying, and rolling back on failure. Run control, result delivery, and reply delivery live in `src/interface/`.

### 3.10 Learning

Learning has three paths.

Workflows: `DagStore` (`src/agentic/dag_store.py`) persists DAGs to files under the Aidon home with `save`, `learn`, `get`, `list_dags`, and `delete`, and uses a similarity threshold from the experience module to decide recall relevance. Adaptation is handled in `src/agentic/adapt.py`, which extracts distinctive words, builds a word map between an old and a new goal, rewrites node arguments through `_replace_in_args`, generalizes nodes, instantiates templates, and adapts the tools and skills a workflow used. `DAG.adapt_dag` checks whether an assumption still holds between the old and new goal, so adaptation is conditional rather than blind.

Capabilities: the plugin system in `src/capabilities/plugins.py` treats a plugin as a directory containing a manifest and module files. `preflight_plugin` runs it in the sandbox first and scans it (`scan_plugin`, with blocking types, a size cap, and name and secret patterns), `ask_plugin_approval` puts adoption to the human, and `commit_plugin` records it under a lock. Adopted tools are usable immediately in the current run and in every later goal. `PluginRegistry.adopt` ties this together, and `tool_owner` and `tool_names` track provenance.

Skills: `LifecycleStore` (`src/capabilities/skill_lifecycle.py`) tracks each skill's state and records successes, failures, and learns, with a governor check bounding learns per day. Per the README, skills move candidate → validated → trusted, and only trusted skills enter plan prompts. `run_learn_cycle` (`src/agentic/learn_cycle.py`) is an idle self-improvement pass over the skill library that can consolidate and auto-retire.

Budgets and caps: `Governor` (`src/agentic/governor.py`) enforces file-based per-conversation caps on calls, tokens, and learns, and is described as failing closed.

### 3.11 Reporting

`RunReport` and the formatting helpers `format_run_stats`, `format_duration`, and `format_elapsed` in `src/agentic/run_types.py` and `src/agentic/elapsed.py` produce run summaries, with delivery and reporting handled in the interface package.

## 4. Evaluation

The snapshot supports a qualitative evaluation only. It contains no benchmark results, no accuracy figures, and no latency or cost measurements, and none are reported here.

**What the snapshot substantiates.**

*Complete ordered pipeline.* All seven stages the README describes — mode selection, research and recall, planning, sandboxed execution with verification and bounded repair, human approval, live execution with rollback, and learning — have corresponding code in the snapshot, and the seams between them are explicit function signatures rather than prose.

*Verification by code.* The verifier reads deliverables out of PDF, office, and binary files, computes ledger totals, converts currency amounts to integer cents, and evaluates named criteria. This is a concrete, checkable notion of "done" rather than a model's opinion.

*Bounded autonomy.* Three independent bounds are visible: an attempt bound on repair (stated as at most three), a governance bound on calls, tokens, and learns per conversation, and an approval bound that fails closed on timeout.

*Isolation as a parameter.* The sandbox exposes resource limits, a backend selector, a network flag, and an isolation requirement, and the tree contains a dedicated isolation-probe module alongside a rules directory.

*Pluggable storage and models.* Four memory backends with hybrid ranking, and one model-client interface with three concrete implementations plus a fake, mean the system is not tied to a single vector store or provider.

*Multiple surfaces.* The tree contains a WebUI with many page modules, a REPL, WhatsApp and Slack inbound paths, an HTTP v1 API, and an MCP server and client, matching the README's claim that the same conversation works across chat, messaging, and command line.

**What the snapshot does not substantiate.**

The tree contains modules named `benchmark.py`, `eval.py`, `metrics.py`, and `autonomy_metrics.py` under `src/agentic/`, and the demo directory contains an intro deck. Because the snapshot provides signatures without bodies and no result artifacts, nothing can be said about what these modules measure or what they produce. The demo video link in the README is marked "coming soon." The README itself states that the implementation is still under development and that components continue to be tested as features are added.

## 5. Limitations

- **Experimental and short-lived.** The repository is badged experimental, was written between October 26 and November 4, 2026, and the README states that not all planned agentic capabilities are implemented.
- **No measurements.** There are no benchmarks, accuracy figures, or speed claims anywhere in the snapshot. Claims about token or call savings from workflow reuse are stated as design intent, not measured.
- **Capability growth is limited to what the primitives allow.** The README's future section states that cube, sphere, and cylinder primitives exist, and that a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet.
- **No dedicated live toolset.** Individual live tools exist (YouTube, webcam), but a dedicated live toolset as a subsystem, distinct from sandbox tools, does not.
- **Isolation is configurable, not guaranteed.** `Sandbox` takes `require_isolation` and a backend selector as constructor arguments, and the README describes a stronger Tier-2 backend as a spike with bubblewrap remaining the default until probes indicate otherwise.
- **Plan validation is not yet deterministic across artifacts.** The README lists a canonical plan format plus a cross-file validator — so that plan, ledger, and deliverables must agree by code before approval — as not built. Today, agreement is enforced by the per-criterion verifier rather than by a global artifact consistency check.
- **Optional integrations require their own credentials.** Web search, YouTube, Gmail, Slack, Playwright MCP, and TTS each depend on external configuration or keys.
- **Data leaves the machine when the user chooses remote services.** The README notes that selecting Modal sends the configured sandbox workdir to Modal, and that integrations such as Fish Audio, Gmail, or Slack send the data their features require.
- **The biological simulation layer is an idea only**, listed as direction rather than implementation.

## 6. Conclusion

Aidon is a compact, self-hosted agent whose central design choice is to place two hard seams inside an otherwise autonomous loop: a code verifier that must confirm a deliverable against explicit acceptance criteria, and a human approval gate that must open before anything consequential goes live and closes if it is not answered. Around those seams it assembles an ordered pipeline — mode selection, interview to verified specification, source-backed research and hybrid memory recall, DAG planning with dependencies and criteria, isolated execution with bounded repair, approved live execution with rollback, and persistence of workflows and skills for reuse. The snapshot of the repository shows this pipeline implemented end to end across five packages, with pluggable memory backends, multiple sandbox backends, and a single model-client interface spanning local and remote models. It contains no measurements, so the contribution here is architectural: a worked example of an agent whose autonomy is bounded by consent and by evidence rather than by prompt discipline alone.

## References

1. OppaAI. *Aidon: Autonomous AI agent for safe, verifiable goal execution.* Repository README, commit `5ecbbdec`, 2026-11-04. Describes the four hackathon capabilities, the seven-step goal flow, the model and supporting stack, the quickstart, and the post-hackathon roadmap.
2. Aidon repository tree snapshot (`src/`, vendor and static excluded). Enumerates the grouped package layout under `src/system`, `src/memory`, `src/agentic`, `src/interface`, `src/capabilities`, and `src/social`, plus `docker/` and `compose.yaml`.
3. Aidon core structure snapshot (v1, signatures without bodies). Provides the imports, classes, and function signatures for 24 flow-critical files, including `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
4. Aidon documentation set, referenced by the README: `docs/FEATURES.md` (capabilities and workflow diagrams), `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md` (trust boundaries and safe operation), `docs/ARCHITECTURE.md` (run order, components, storage, and security boundaries), and `docs/ROADMAP.md` (what is built, what is not built, and what is post-hackathon).
5. Aidon DeepWiki documentation portal, linked from the README at `deepwiki.com/OppaAI/Aidon`.
6. Aidon demo deck, `demo/assets/index.html`, referenced from the README as a standalone intro deck.
7. Aidon packaging artifacts: `docker/Dockerfile`, build ignore rules, the opt-in desktop demo launcher, and `compose.yaml` with standard, development, desktop, and clean-home profiles.
8. Module docstrings quoted in this paper, including "Goal loop: plan, execute in sandbox, verify, approve, learn" (`src/agentic/loop.py`), "Interview to a verified spec, in chat, not in cards" (`src/agentic/interview.py`), "Real research: facts with sources, not model assertions" (`src/agentic/research.py`), "Verifier: evidence, not assertion" (`src/agentic/verify.py`), "Approval gate: the human decides before any live action" (`src/interface/approval.py`), "Sandbox: run a command in an isolated workdir, or say so loudly" (`src/capabilities/sandbox.py`), "Sandbox tools: the only tools the loop executes directly" (`src/capabilities/tools.py`), "Adapt a saved workflow to a new goal, instead of replaying it blindly" (`src/agentic/adapt.py`), and "Governor, Aidon governor concept, rebuilt, file-based caps, fail closed" (`src/agentic/governor.py`).