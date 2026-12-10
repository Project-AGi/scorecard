# Aidon: A Human-Gated, Verifiable Agent for Natural-Language Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent that takes a single goal expressed in plain language and carries it through research, planning, sandboxed execution, code-based verification, human approval, live execution, and learning. The system is designed around one premise: most people who want AI to complete complex tasks cannot write effective prompts or sequence the steps themselves, so the agent should derive the workflow rather than the user. Aidon accepts goals from a WebUI, a conversational command line, WhatsApp, or Slack; it can run in Plan mode (default), Ask mode (a guided interview that produces a verified specification), or Execute mode, and it can consume an attached spec sheet. Plans are represented as directed acyclic graphs of steps carrying dependencies, deliverables, and acceptance criteria. Work runs first in a sandbox (Modal, Docker, subprocess, or a VM over SSH), is verified by code rather than by model assertion, and only failed steps are repaired, at most three attempts. Every consequential live action passes a single human decision card that fails closed on timeout. Completed workflows and newly adopted tools and skills are persisted so that similar future goals can recall and adapt them. This paper describes the architecture and pipeline as documented in a pinned snapshot of the repository, and states plainly what the snapshot does and does not evidence.

## 1. Introduction

A recurring friction in using large language models for multi-step work is that the burden of decomposition falls on the user. The Aidon README states the problem directly: many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon's response is to move the decomposition inside the system: the user states a goal, and the agent interviews, researches, plans, executes, verifies, asks for approval, and records what it learned.

Four capabilities are presented as the project's contribution:

1. **Natural language and interview as source input.** Goals are understood in plain language, and a guided interview can fill in missing details, so that people without programming or AI experience can drive an agent by talking to it. The same conversation works in chat, on WhatsApp or Slack, or on the command line.
2. **Self-extension through tools and skills.** Aidon can draft tools, test them in a sandbox, scan them for unsafe patterns, and adopt them on human approval; skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
3. **A human in the loop for decisions.** Every consequential action passes human review before it goes live, with verification and rollback on failure; the approval card fails closed on timeout.
4. **DAG workflows from successful runs.** Plans are DAGs with dependencies, deliverables, and acceptance criteria; eligible successful workflows are saved and can be recalled and adapted to similar goals.

The implementation was written from scratch during a ten-day hackathon (October 26 – November 4, 2026) and is explicitly experimental. This paper is a description of the system as it appears in a pinned snapshot, not a report of measured performance.

## 2. Related Work

Aidon sits in the broad space of autonomous language-model agents: systems that accept a high-level instruction and decompose it into tool calls. Compared with prompt-driven assistants, Aidon's distinguishing design choices are (a) an explicit graph representation of the plan rather than a linear instruction list, (b) a code-based verifier that inspects deliverables instead of trusting the model's own account of success, (c) a mandatory human approval gate before live side effects, and (d) a persistent workflow library that supports adaptation rather than blind replay. Compared with agent frameworks that expose tools directly to the model, Aidon separates a small set of sandbox tools that the loop executes directly from a plugin system whose additions must be scanned, sandbox-tested, and human-approved before use.

The snapshot does not include comparisons against other agent systems, and no benchmark against alternative architectures is reported. The related-work positioning above is therefore descriptive of Aidon's own design posture, drawn from its README and source layout, rather than an empirical comparison.

## 3. Method and Architecture

Aidon's code is grouped under `src/` into `system/` (configuration, model client, entry point), `agentic/` (goal loop, DAG, adaptation, interview, validation, budgets, trace, research), `interface/` (WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control), `capabilities/` (sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video), `social/` (one-way publishing and YouTube), and `memory/` (stores, embeddings, records, entity graph, knowledge base, experience, redaction). The pipeline below follows the order in which these components are engaged.

### 3.1 Entry, configuration, and runtime construction

`src/system/main.py` is the command line. `main(argv)` builds a parser (`cli_parser.build_parser`), loads configuration, and dispatches to the WebUI (`cli_webui.run_webui`), the conversational REPL, or a one-shot goal run. Configuration is loaded by `Config.load(home)` from the environment and `$AIDON_HOME/.env`, with helpers for the workdir, library directory, ingest path, and home creation.

`src/system/runtime.py` supplies the shared construction helpers used by both CLI and service startup: `_make_memory` and the lazy `_LazyMemory` wrapper, `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_network_available`, `_run_workspace`, `_run_sandbox`, `_cli_gate`, `_scheduled_gate`, and `_startup_style`. Model access is abstracted behind `ModelClient` in `src/system/model_client.py`, with `HttpModelClient` (OpenAI-style endpoint, key, model), `NativeModelClient` (native chat API with `think` and `num_ctx`), `MetaModelAPIClient`, and a `FakeClient` used for deterministic replies. `ChatResponse` parses native and OpenAI-style tool calls and can estimate tokens; `Message` supports text, image, and image-file messages.

The `Governor` (`src/agentic/governor.py`) enforces file-based caps on calls, tokens, and learns per conversation and fails closed.

### 3.2 Mode selection

The README describes four entry paths: **Plan mode** (default), **Ask mode** (a guided interview producing a verified spec), an **attached spec sheet** that supplies requirements directly, and **Execute mode** (straight through). `GoalRunner` carries a `mode` argument and a `question_ask` argument, and the interface layer contains `mode_stops.py` for mode-related stopping behaviour.

### 3.3 Interview to a verified specification

`src/agentic/interview.py` implements the interview "in chat, not in cards." `InterviewRunner.start_from_message(message, ask, approve, use_memory)` drives the exchange, `_reply` produces the model turn, `_prefill` seeds a spec from a previous one, `_record_exchange` logs turns, and `_goals_related` compares a new goal against a previous one. `load_attached_spec(sheet_text, approve)` ingests a user-supplied sheet, and `_save_spec` persists the result.

The specification itself is `Spec` in `src/agentic/spec.py`, a dataclass with `to_dict`, `from_dict`, and `verify`. `spec_sheet` and `spec_sheet_md` render it, `parse_spec_sheet` parses Markdown back into a `Spec`, `SPEC_SHEET_TEMPLATE` and `PLACEHOLDERS` define the sheet format, and `_parse_budget` extracts budget values. Verification of the spec is a code operation, not a model judgement.

### 3.4 Research and recall

`src/agentic/research.py` implements research as "facts with sources, not model assertions." `Researcher` is constructed with a timeout, an allowlist, grants, parallel tools, a local-access flag, and a cache; `fetch(url)` retrieves a page (with `_NoRedirect` controlling redirects) and `research(question, urls, claims)` produces a `ResearchReport` of `Source`-backed items. Web search is served by Tavily or SearXNG when configured, and YouTube search, metadata, and transcripts live in `src/social/`.

Recall runs over the memory framework in `src/memory/memory.py`. `Memory` records short-term and episodic points (`record_stm`, `record_episodic`, `record_image`, `remember`), recalls with `recall` and `recall_both` across episode and knowledge collections, and maintains conversation history and summaries. Backends are implemented in `src/memory/stores.py`: `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore`, with `make_store` selecting among them. Ranking is hybrid — `_cosine` for dense similarity, `_rrf` for reciprocal rank fusion, and `_hybrid_search` combining dense and sparse signals, with `retention_rank` applying retention ordering. Embeddings come from EmbeddingGemma 2 loaded locally through Sentence Transformers; optional FastEmbed/SPLADE adds learned sparse retrieval, and keyword vectors are used when it is not enabled. The README states that facts are admitted only when a source excerpt contains them.

### 3.5 Planning as a DAG

`PlanningMixin` in `src/agentic/planning.py` builds the plan: `_plan(goal, failure_context, spec, research_context, skill_full, triage_note)` produces a `Plan` of `Step` objects with deliverables and acceptance criteria, `_memory_context` and `_memory_query_variants` supply recalled context, `_failure_lessons_note` injects prior failure lessons, `_research_and_replan` revises the plan after research, and `_fallback_image_edit_plan` provides a fallback for image-edit goals. `MAX_REPLANS` bounds replanning and `MAX_PLAN_REPAIRS` bounds plan repair.

The graph representation is in `src/agentic/dag.py`. `DAGNode` and `DAG` support `add`, `remove`, `modify`, `reorder`, `validate`, `validate_strict`, `topological_order`, `compute_levels`, `to_plan_steps`, `snapshot`, and `relativize`. `dag_from_experience` reconstructs a DAG from a stored experience, `_assumption_holds` tests whether an assumption still applies to a new goal, and `adapt_dag`, `compose_dags`, and `combine_dags` support adaptation and composition. `route_executor(node)` selects the executor for a node.

### 3.6 Sandboxed execution

Execution is coordinated by `PlanRunMixin._execute_plan(goal, plan)` in `src/agentic/plan_run.py` and by `DAGExecutor` in `src/agentic/dag_executor.py`. The executor maintains per-node checkpoints (`_checkpoint_key`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`), a DAG fingerprint for identity (`_dag_fingerprint`, `_ensure_identity`), and offers `execute`, `execute_parallel(max_workers)`, `resume`, and `partial_results`, with `_is_transient` distinguishing transient failures.

Commands run through `Sandbox` in `src/capabilities/sandbox.py`, constructed with a workdir, timeout, memory, process, file-size, and CPU limits, a backend, a network flag, and a `require_isolation` flag. `isolated()` reports whether isolation is actually in force, `run(command, env, input_text)` executes, `_apply_resource_limits` applies limits, `_bwrap_argv` builds the bubblewrap invocation, and `_interpreter_exposes` inspects interpreter exposure. `SandboxResult.ok()` reports success. The README names Modal Sandbox, Docker, subprocess, and SSH-to-VM as backends.

`ToolRegistry` in `src/capabilities/tools.py` is described as "the only tools the loop executes directly." It is constructed with a workdir, sandbox, `versioned_writes`, and `network_available`, and exposes `call(name, args)` and `names()`, with `_confined` confining paths and `_calc` evaluating expressions. `ToolDispatchMixin` in `src/agentic/tool_dispatch.py` dispatches calls and normalises shell arguments.

### 3.7 Verification by code

`src/agentic/verify.py` verifies deliverables rather than accepting claims. `verify_plan(workdir, deliverables, criteria)` checks each criterion via `check_criterion`, and `read_deliverable` extracts content from files, with `_extract_pdf_text`, `_extract_office_text`, and `_extract_binary_text` covering PDF, office, and binary formats. Domain-specific criteria include `budget_currency_criteria` (with `_ledger_total` and `_currency_cents`), `requested_shopping_item_criteria`, and `requested_exact_content_criteria`. An optional model second opinion exists (`verifier_model.py`, `_model_verifier_wanted`, `_model_verifier_mode`) and is off by default per the README.

### 3.8 Human approval

`ApprovalGate` in `src/interface/approval.py` is the human decision point: constructed with a `decide` callable, a timeout, and a policy, it exposes `ask(kind, title, body)` and returns a `Decision`. The README specifies one decision card before any live action, fail-closed behaviour on timeout, and approval or rejection by replying `approve` or `reject` on WhatsApp or Slack. Related interface modules include `preapproval.py`, `preapproval_gate.py`, `run_control.py`, and `messaging.py`.

### 3.9 Live execution

After approval, only the approved actions run. The README states that live execution is verified and rolled back on failure; `plan_is_reversible` in `run_types.py` and `SIDE_EFFECT_TOOL_WORDS` classify side-effecting tools, and `file_versions.py` plus the `versioned_writes` flag support reversible file writes.

### 3.10 Learning and reuse

Successful runs are persisted. `DagStore` in `src/agentic/dag_store.py` is a file-based DAG library for the WebUI DAG editor, with `list_dags`, `get`, `save`, `learn`, and `delete`. `src/memory/experience.py` stores experiences and exposes `dag_similarity_threshold` and `goal_shape_for`. `src/agentic/adapt.py` adapts a saved workflow to a new goal instead of replaying it blindly: `distinctive_words`, `_word_map`, `_replace_word`, `_replace_in_args`, `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, and `adapt_experience`. `RunFinalizationMixin` and `run_finalization.py` close out a run.

Tool and skill growth runs through `PluginRegistry` in `src/capabilities/plugins.py`: `preflight_plugin` and `Preflight` prepare a candidate, `scan_plugin` and `plugin_scan` produce findings against blocking types, size limits, name and secret patterns, `ask_plugin_approval` requests human approval, and `commit_plugin` adopts the plugin. `PluginRegistry.call` dispatches to adopted tools, `skill_texts` and `_trusted_skill_stems` expose only trusted skills, and `adopt` performs adoption. `LifecycleStore` in `src/capabilities/skill_lifecycle.py` tracks state and records successes, failures, and learns, with `governor_check` capping learns per day. `run_learn_cycle` in `src/agentic/learn_cycle.py` performs an idle self-improvement pass over the skill library, with `_consolidate` merging and retiring entries.

## 4. Evaluation

The evaluation available from the snapshot is functional and qualitative; **the snapshot contains no benchmark numbers, accuracy figures, or latency or cost measurements**, and none are reported here.

What the snapshot establishes:

- **Runnable entry points.** `./setup.sh`, `./launch.sh` (WebUI at `http://127.0.0.1:8765/`), `./launch.sh --cli`, `./launch.sh goal "Plan a dinner for two"`, and `python -m src.system.main goal "..."`.
- **Multiple input surfaces.** WebUI, conversational CLI, WhatsApp, and Slack are described in the README; the interface package contains `webui*.py`, `repl.py`, `whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`, `messaging.py`, `v1.py`, and MCP server/client modules.
- **Multiple execution backends.** Modal Sandbox, Docker, subprocess, and SSH-to-VM are named in the README; `Sandbox` exposes a backend parameter, `require_isolation`, and a bubblewrap path.
- **Deterministic testing affordance.** `FakeClient` provides a scripted model reply, and `benchmark.py`, `eval.py`, `metrics.py`, `autonomy_metrics.py`, `trace.py`, and `security_probe.py` exist in the tree. Their presence is evidence of instrumentation, not of results.
- **Model configuration.** Muse Spark Open (Baseten) as the agentic reasoning model, Llama 3.2 via local Ollama for front-end chat, Clef 9B for compact routing and ranking decisions, EmbeddingGemma 2 for embeddings, Muse Image 1.0 for optional image work, Muse Voice Transcribe for speech-to-text, SAM for segmentation, and Fish Audio for text-to-speech.
- **Deployment posture.** There is no central Aidon-hosted service; the app and WebUI run on the user's own machine or server, with keys held in local configuration outside the repository.

What the snapshot does not establish: any success rate, any comparison to a baseline, any token or wall-clock cost, and any user study. The README notes that the demo video is "coming soon" and that the project is experimental.

## 5. Limitations

Grounded in the snapshot:

- **Maturity.** The project was built in ten days, is labelled experimental, and the README states that not all planned agentic capabilities are implemented and that components continue to be tested.
- **3D asset generation.** Cube, sphere, and cylinder primitives exist; an arbitrary crate, chair, or sword does not yet yield a usable mesh.
- **No dedicated live toolset.** Individual live tools exist (YouTube, webcam); a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet.
- **Sandbox backend.** A stronger Tier-2 backend is a spike only; bubblewrap remains the default until probes say otherwise.
- **Plan validation is not deterministic across files.** A canonical plan format plus a cross-file validator, so that plan, ledger, and deliverables must agree by code before approval, is listed as future work.
- **Bounded repair.** Failed steps are repaired at most three attempts (`MAX_ATTEMPTS`), and replanning is bounded by `MAX_REPLANS`.
- **Fail-closed approval.** A timed-out approval card blocks progress rather than proceeding.
- **Verifier conservatism.** The optional model second opinion is off by default, so verification rests on code checks.
- **External dependencies.** Integrations such as Tavily or SearXNG, YouTube Data API, Gmail, Slack, Fish Audio, Playwright MCP, and Modal each require their own configuration or credentials.
- **No reported measurements.** As noted above, the snapshot supplies no quantitative evaluation.

## 6. Conclusion

Aidon is an experimental agent that converts a plain-language goal into a verified, human-approved piece of work. Its contribution as documented in the snapshot is architectural rather than empirical: a mode-selecting intake that can interview a user into a code-verified specification; source-backed research with hybrid dense-and-sparse recall; plans expressed as DAGs with dependencies, deliverables, and acceptance criteria; sandboxed execution with checkpointed, resumable, parallel-capable step execution; code-based verification of deliverables; a single fail-closed human approval gate before live actions; and a persistent library of DAGs, tools, and skills that supports adaptation of past workflows to similar goals. The system is deliberately human-gated and deliberately conservative — bounded repairs, off-by-default model verification, and scanned, sandbox-tested, human-approved capability growth. The honest summary is that the design is present and the evidence for its effectiveness, in this snapshot, is not.

## References

1. **Aidon repository.** `OppaAI/Aidon`, pinned snapshot at commit `5ecbbdec`, dated 2026-11-04. Licensed Apache-2.0. Status: experimental. Start date: October 26, 2026.
2. **README.md.** Project description, the four hackathon capabilities, the seven-step goal pipeline, model and service stack, layout summary, quickstart, and the post-hackathon future-work list.
3. **docs/FEATURES.md** — the four hackathon capabilities and Mermaid workflow diagrams (referenced from the README; not included in the snapshot).
4. **docs/INSTALLATION.md** — prerequisites, setup, and launch (referenced; not included in the snapshot).
5. **docs/CONFIGURATION.md** — models, `.env`, and the Aidon home (referenced; not included in the snapshot).
6. **docs/USAGE.md** — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP (referenced; not included in the snapshot).
7. **docs/SECURITY.md** — trust boundaries and safe operation (referenced; not included in the snapshot).
8. **docs/ARCHITECTURE.md** — run order, components, storage, and security boundaries (referenced; not included in the snapshot).
9. **docs/ROADMAP.md** — what is built, what is not built yet, and what is post-hackathon (referenced; not included in the snapshot).
10. **Source tree snapshot.** `src/` layout with `agentic/`, `capabilities/`, `interface/`, `memory/`, `social/`, and `system/` groups, plus `docker/` and `compose.yaml`.
11. **Core structure snapshot (v1).** Import, class, and function signatures without bodies for 24 flow-critical files, including `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `interview.py`, `spec.py`, `research.py`, `planning.py`, `dag.py`, `adapt.py`, `dag_executor.py`, `plan_run.py`, `verify.py`, `dag_store.py`, `learn_cycle.py`, `governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
12. **demo/assets/index.html** — the standalone Aidon intro deck referenced from the README.