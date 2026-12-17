<tool_call>thinking_effort>high<tool_call>thinking>
The user wants me to write a single Markdown file PAPER.md, an arXiv-style research paper about Aidon, based on the pinned snapshot. I must read the snapshot, write the paper with required structure: title, abstract, introduction, related work, method/architecture, evaluation, limitations, conclusion, references. No invented components, no invented benchmark numbers, no other systems mentioned. References should be descriptive references to the snapshot and its documents (README, TREE, STRUCTURE, the Aidon repository). Return ONLY the Markdown file contents, no markdown fences, no commentary.

Let me carefully parse the snapshot to ground the paper in what's actually there.

Key facts from snapshot:

README:
- Aidon: "Autonomous AI agent for safe, verifiable goal execution." Status experimental, started October 26, 2026, hackathon codebase, four capabilities:
  1. Human Natural Language and Interview as source input — goals in plain natural language, interview user to fill missing details, plan mode default, Ask mode for guided interview producing verified spec, attached spec sheet, Execute mode; conversation works in chat, WhatsApp, Slack, CLI.
  2. Grows its own capabilities with tools/skills creation — drafting, sandbox-testing, adopting tools and skills that plug into agentic workflows, niche ones tailored to user's task. Tool plugin = directory with manifest and module files; tested in sandbox first, scanned for unsafe patterns, adopted only on human approval, after which tools usable immediately in current run and every later goal. Skills follow candidate → validated → trusted lifecycle, only trusted skills enter plan prompts.
  3. Keeps a human in the loop for decision — every consequential action passes through human review and approval before it goes live, verification and rollback on failure, agent's autonomy never outruns owner's consent. Nothing unproven goes live: work runs in sandbox first, verified by code, only failed steps are repaired (at most 3 attempts); approval card fails closed on timeout, approvals can also be given by replying approve or reject on WhatsApp or Slack.
  4. DAG graph generation of workflows after successful runs — plans represented as DAGs of steps with dependencies, deliverables, acceptance criteria, so agent knows what depends on what and what "done" means for each step. Eligible successful workflows saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

- Meta models: Muse Spark Open (Baseten) reasoning engine; Muse Image 1.0; Muse Voice Transcribe; Llama 3.2 via Ollama front-end; SAM for segmentation; Fish Audio TTS; Clef 9B decision model; EmbeddingGemma 2 embedding.
- Supporting stack: local Ollama Llama 3.2 front-end chat; Clef 9B decision model for compact routing; EmbeddingGemma 2 with SQLite+FAISS or Qdrant memory (RAG); Fish Audio TTS; Modal sandbox and Clef inference; local Bubblewrap and Docker; SSH to VM; Tavily/SearXNG web search; YouTube Data API, Gmail API, Slack API; Playwright MCP; Three.js/three-vrm; FFmpeg/Pillow. No central Aidon-hosted service; app and WebUI run on own computer/server; keys in local Aidon configuration.
- Layout: src/ groups: system (config, model client, main.py), memory (SQLite+FAISS and Qdrant stores, embedder, application records, entity graph, KB, experience, redaction), agentic (goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research), interface (WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control), capabilities (sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video), social (one-way social publishing, Threads/Instagram, YouTube search, metadata, transcripts), docker, compose.yaml.
- Future post-hackathon: procedural 3D game-asset generation (prims exist, no usable mesh for arbitrary crate/chair/sword); dedicated live toolset (individual live tools exist, dedicated live toolset subsystem not yet); stronger sandbox backend spike (Tier-2 backend behind isolation seam, bubblewrap default); deterministic plan validation (canonical plan format plus cross-file validator so plan, ledger, deliverables must agree by code before approval); Biological Simulation Layer with Fruit fly connectome (bio-inspired neural circuits, RL with reward signals, adaptive neural processes, emergent decision-making, long-term question of machine sentience).

Source tree: src/ with many files.

Core structure signatures:
- src/system/main.py: entry point, runs GoalRunner, FakeClient, Sandbox, etc.
- src/system/model_client.py: ModelClient interface, HttpModelClient, NativeModelClient, MetaModelAPIClient, FakeClient, Message, ToolCall, ChatResponse, estimate_tokens, image_message etc. MetaModelAPIClient uses Meta Model API for chat, image, ASR, segmentation, TTS providers.
- src/system/config.py: Config loaded from env and .env, home, workdir, library_dir, ingest_path, ensure_home.
- src/system/runtime.py: runtime helpers, _make_memory, _make_governor, _make_web_researcher, _run_sandbox, _run_workspace, _scheduled_gate, _startup_style, make_deep_researcher, _LazyMemory.
- src/agentic/loop.py: GoalRunner — goal loop: plan, execute in sandbox, verify, approve, learn. run_react, GoalRunner with many params: client, sandbox, gate, home, memory, conversation_id, plugins, execution_backend, budget, trace, model_verifier, kernel_mode, semantic_router, use_semantic_router_skip, run_id, run_control, researcher, extra_tools, router, versioned_writes, network_available, guidance, image_paths, force_web, stream_callback, conversation_context, route_callback, trace_callback, allowed_side_effect_tools, gate_context, think_max, research_mode, deep_researcher, deadline_seconds, mode, question_ask, conversation_key, resume_plan, clef_client, acquisition_governor, resume_interview, conversation_thread_id. Methods: _chat, _chat_goal_with_memory, _backend_name, run (goal, spec, research_report, live_actions), _propose_join_step, _is_image_edit_goal, _composed_plan.
- src/agentic/interview.py: InterviewRunner — interview to verified spec in chat. start_from_message, ensure_template, _save_spec, load_attached_spec, _prefill, _record_exchange.
- src/agentic/spec.py: Spec model and Markdown sheet parsing. to_dict, from_dict, verify, spec_sheet, spec_sheet_md, parse_spec_sheet, _parse_budget, PLACEHOLDERS, SPEC_SHEET_TEMPLATE.
- src/agentic/research.py: Researcher — real research: facts with sources, not model assertions. Source, ResearchReport, fetch, research, allowlist, grants, parallel_tools, allow_local, cache.
- src/agentic/planning.py: PlanningMixin — _plan, _research_and_replan, _failure_lessons_note, _memory_query_variants, _memory_context, _fallback_image_edit_plan.
- src/agentic/dag.py: DAG — adaptive DAG, edits its own workflow by task not tool list. DAGNode, DAG with snapshot, add, remove, modify, reorder, relativize, validate, validate_strict, topological_order, to_plan_steps, compute_levels, dag_from_experience, _assumption_holds, adapt_dag, compose_dags, combine_dags. route_executor, relativize_paths, _relativize_value.
- src/agentic/adapt.py: adapt_dag, adapt_tools_skills, adapt_experience, instantiate_template, generalize_nodes, distinctive_words, _word_map, _replace_word, _replace_in_args.
- src/agentic/dag_executor.py: DAGExecutor — crash-resume checkpoints. _is_transient, resolve_parallel_workers, execute, execute_parallel, resume, partial_results, _checkpoint_key, _dag_fingerprint, _ensure_identity, _get_checkpoint, _set_checkpoint, _clear_checkpoint, _clear_all_checkpoints.
- src/agentic/plan_run.py: PlanRunMixin — _execute_plan, plan-wide validation, repair, execution coordinator.
- src/agentic/verify.py: Verifier — evidence not assertion. verify_plan, budget_currency_criteria, requested_exact_content_criteria, requested_shopping_item_criteria, check_criterion, requested_shopping_item_criteria, requested_exact_content_criteria, _extract_pdf_text, _extract_office_text, _extract_binary_text, read_deliverable, _ledger_total, _currency_cents, _currency_list, _relative_name, resolve_in_workdir, zlib/pdf literal extraction.
- src/agentic/dag_store.py: DagStore — file-based DAG library for WebUI DAG editor. list_dags, get, save, learn, delete, _goal_words, _goal_slug, _safe_id.
- src/agentic/learn_cycle.py: run_learn_cycle — idle self-improvement cycle over skill library. _keywords, _signature, _consolidate, governor_check.
- src/agentic/governor.py: Governor — Aidon governor concept, rebuilt, file-based caps, fail closed. check, record, _load, _path, __init__ with max_calls, max_tokens, max_learns, fail closed.
- src/memory/memory.py: Memory — SQLite+FAISS preferred with Qdrant fallback. record, record_image, record_stm, record_episodic, remember, recall, recall_both, forget_search, forget, prune, promote_to_ltm, list_points, iter_points, conversation_history, conversation_context, record_summary.
- src/memory/stores.py: Point, Hit, retention_rank, _cosine, _rrf, _hybrid_search, InMemoryStore, SQLiteStore, SQLiteFaissStore, QdrantStore, make_store, _sparse_from_text, _shared_client, _close_clients, _make_index, _faiss_id, _normalized, _rebuild_index, _scroll_filtered, list_filtered, search, upsert, get, delete, set_payload, delete_where, iter_points, list_points, make_store.
- src/capabilities/sandbox.py: Sandbox — run a command in an isolated workdir, or say so loudly. SandboxResult, isolated, run, _apply_resource_limits, _bwrap_argv, _interpreter_exposes, __init__ with workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation.
- src/capabilities/tools.py: Sandbox tools — only tools the loop executes directly. ToolResult (confined to workdir), Tool, ToolRegistry (workdir, sandbox, versioned_writes, network_available), call, names.
- src/capabilities/plugins.py: Tool, skill, and plugin system, arena side. Plugin, ScanFinding, Preflight, preflight_plugin, ask_plugin_approval, _commit_plugin_locked, _toolbox_lock, commit_plugin, PluginRegistry (home), load_all, _load_all_locked, tool_names, tool_owner, skill_texts, _trusted_skill_stems, call, context_for, adopt, plugin_tree_size, plugin_is_adopted, plugin_tree_hash, sandbox_module_paths, scan_plugin, _capability_policy, _existing_approved_plugin, adoption_gate, load_plugin.
- src/capabilities/skill_lifecycle.py: Skill and plugin lifecycle, governor, stdlib only. LifecycleStore, state, record_success, record_failure, record_learn, governor_check, _load, _save, _entry, _keywords, _signature, _consolidate, run_learn_cycle.
- src/interface/approval.py: Approval gate — human decides before any live action. Decision, ApprovalGate (decide, timeout_seconds, policy), ask, __init__.
- src/interface/ (many files): approval, autonomy, factory_page, interview_store, mcp_client, mcp_http, mcp_oauth, mcp_server, messaging, mode_stops, phrasing, practice, practice_schedule, preapproval, preapproval_gate, repl, reply_delivery, report, result_delivery, run_control, scheduler_loop, slack_inbound, slack_inbox, slack_polling, surfaces, triggers, v1, webui, webui_auth, webui_capabilities, webui_data, webui_http, webui_labs, webui_messaging, webui_pages, webui_runs, webui_settings, webui_settings_page, webui_studios, webui_style, webui_workflows, whatsapp, apikeys, cli_inspect, cli_media, cli_parser, cli_webui, factory_page.
- src/system/ (many): cli_inspect, cli_media, cli_parser, cli_webui, config, diagnostics, goal_tool_computer, goal_tool_creation, goal_tool_mcp, goal_tool_research, goal_tools, main, model_client, model_router, runtime.

The user says: "Write it as a research paper: title, abstract, introduction, related work, method, evaluation, limitations, conclusion, and references."

Constraints: no invented components, no invented connections, no invented capabilities. If a component, step, or capability is not in snapshot, do not describe it. No benchmark numbers, accuracy figures, or speed claims. No other systems (AuRoRA, CNC, TIC, HRM). Keep single file. Return ONLY the Markdown file contents, no markdown fences, no commentary.

So the paper should be grounded in the snapshot. I need to be careful: related work should be honest and general, do not invent citations to real papers. So related work should discuss related approaches to autonomous agents — but without fake citations. I can describe related work in general terms without naming specific fake papers. Maybe say "related work on autonomous agents and goal execution spans..." without inventing specific paper names. The instruction says "do not invent citations to real papers." So I should avoid naming real papers like "DAG-based agents" with specific authors. I can reference general categories: tool-use agents, research agents, autonomous planning agents, etc., but not cite specific papers. I could mention categories like "autonomous agents that use structured planning graphs" and "agents with human approval gates" without naming real papers. That's safe.

Evaluation: "what Aidon can do, described honestly from the snapshot only. Do not invent benchmark numbers, accuracy figures, or speed claims. If the snapshot gives no measurement for something, say so instead of making one up." So the evaluation section should describe capabilities: e.g., it can perform goal execution with sandbox execution, verification, approval, learning, DAG generation; it supports chat/WhatsApp/Slack/CLI; memory RAG with SQLite+FAISS/Qdrant; tools and plugins with sandbox testing and approval; DAG workflows saved and recalled; interviews to verified specs; etc. But no benchmark numbers. I should state that the snapshot does not provide benchmark measurements, so evaluation is limited to capability descriptions. I can say "No quantitative benchmarks are included in the snapshot; the paper therefore describes Aidon's capabilities and pipeline rather than reporting measured performance." That's honest.

Limitations: grounded in snapshot. E.g., status experimental, built during 10-day hackathon, not all planned capabilities implemented; future items: procedural 3D game-asset generation, dedicated live toolset, stronger sandbox backend spike, deterministic plan validation, biological simulation layer. Also limitations: no central hosted service, keys remain local; model choices (Muse Spark via Baseten, Llama via Ollama, Clef via Modal) require configuration; some integrations optional (Tavily, YouTube, Gmail, Slack, Playwright, 3D viewer, FFmpeg/Pillow) require own configuration; no quantitative performance claims; approval gating limits autonomy; sandbox backend default bubblewrap with possible Tier-2 spike; deterministic plan validation not yet built. Also limitations: the snapshot shows code under active development, components continue to be tested. Also the future items are not implemented. Also mention that some capabilities (e.g., dedicated live toolset) are not yet built.

Method/Architecture: the goal-execution pipeline, described in order from user's goal to completion. Every step of the flow should appear. Based on README and core structure:

1. Input & mode selection: user gives goal in plain natural language in chat, WhatsApp, Slack, or CLI. Aidon chooses a mode: Plan mode default; Ask mode for guided interview producing verified spec; attached spec sheet can provide requirements; Execute mode.
2. Interview (if needed): InterviewRunner interviews user to fill missing details, producing a verified spec (Spec model with Markdown sheet, verification).
3. Research and recall: web search (Tavily/SearXNG) and YouTube; hybrid recall over past episodes and knowledge/facts (memory with SQLite+FAISS/Qdrant, EmbeddingGemma embeddings, entity graph, KB, experience, RAG). Facts only if source excerpt contains them.
4. Planning: PlanningMixin builds plan: steps, deliverables, acceptance criteria as DAG, not loose list. Plan construction can use research replanning, memory context, failure lessons. Plan is represented as directed acyclic graph of steps with dependencies, deliverables, criteria, so agent knows what depends on what and what done means per step.
5. Learning from past: DAGs saved after successful runs; DagStore file-based library; adapt_dag / adapt_tools_skills / adapt_experience adapt saved workflow to new goal instead of blind replay; recall and adapt to reduce repeated planning.
6. Sandbox execution: DAGExecutor executes in sandbox (Modal Sandbox, Docker, subprocess, or VM over SSH) with crash-resume checkpoints; tools are sandbox tools executed directly by loop; versioned writes, resource limits (bubblewrap, resource limits), isolated workdir. Repair only failed steps, at most 3 attempts (MAX_ATTEMPTS, MAX_PLAN_REPAIRS). Optional model second opinion off by default (model_verifier).
7. Approval: every consequential action passes through ApprovalGate human review before live action; one decision card, fail-closed on timeout; approvals can also be given by replying approve/reject on WhatsApp/Slack.
8. Verification: verifier checks deliverables, criteria (budget currency, exact content, shopping items), evidence not assertion; optional model verifier.
9. Live execution: execute only approved actions, verify, rollback on failure.
10. Learn: persist DAG and new skills; skill lifecycle candidate → validated → trusted; only trusted skills enter plan prompts; idle learn cycle consolidates skill library; governor caps calls/tokens/learns fail closed.

Also supporting infrastructure: model client abstraction (Meta Model API for Muse Spark, Llama via Ollama front-end, Clef 9B decision model, EmbeddingGemma embeddings, etc.), memory stores, interface (WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control), capabilities (sandbox, tools, plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video, social), social.

I need to describe the goal-execution pipeline in order. The README's numbered flow: 1. Choose mode, 2. Research and recall, 3. Plan, 4. Sandbox, 5. Approve, 6. Live, 7. Learn. I'll follow that order, but I can include the supporting steps like interview (part of mode selection), and mention the components from the structure.

Need to mention the supporting stack: models, memory, sandbox, etc. The method section can describe architecture: goal loop (GoalRunner), model client abstraction, memory framework, DAG, tools/plugins, approval gate, verifier, execution, learning.

Evaluation section: describe what Aidon can do from snapshot only. I should not invent numbers. I can say: The snapshot provides no benchmark measurements, so no accuracy, speed, or token-efficiency figures are reported here. Instead, the evaluation is capability-oriented: Aidon can accept natural-language goals in multiple interfaces, interview to verified specs, research with sources, plan into DAGs, execute in sandboxed isolated workdirs with crash-resume checkpoints, require human approval before live actions, verify deliverables by code, repair failed steps up to 3 attempts, and persist learned workflows and skills. It supports optional image, speech-to-text, segmentation, TTS, social publishing, email, GitHub, etc. through configured integrations. I should be honest that the snapshot does not include performance measurements.

Limitations: 
- Status experimental, built during 10-day hackathon; not all planned agentic capabilities implemented.
- Future items not yet built: procedural 3D game-asset generation, dedicated live toolset, stronger sandbox backend (spike only), deterministic plan validation, biological simulation layer.
- No central Aidon-hosted service; requires local setup; keys remain in local configuration; integrations optional and require own configuration.
- Model dependencies: Meta Model API via Baseten, Ollama for Llama 3.2 front-end, Clef via Modal, etc.; availability/cost depends on those providers.
- Approval gate limits autonomy; fail-closed on timeout; sandbox execution requires configured backend.
- Snapshot does not provide quantitative performance evidence; no benchmark results are included.
- Some capabilities may not be fully tested as components continue to be tested.

Conclusion: short summary of contribution.

References: descriptive references to the snapshot and its documents (README, TREE, STRUCTURE, the Aidon repository). Do not invent fake citations to real papers, authors, or DOIs. So I can list references like:
- "Aidon repository (commit 5ecbbdec, 2026-11-04): README, src/ layout, core structure signatures" — descriptive.
- "Aidon README (snapshot): feature description, supporting stack, layout, future roadmap"
- "Aidon source tree (src/, vendor/static excluded): agentic, capabilities, interface, memory, system, social modules"
- "Aidon core structure (v1 snapshot — signatures, no bodies): src/system/main.py, src/system/model_client.py, src/system/config.py, src/system/runtime.py, src/agentic/loop.py, etc."
- "Aidon documents: docs/FEATURES.md, docs/INSTALLATION.md, docs/CONFIGURATION.md, docs/USAGE.md, docs/SECURITY.md, docs/ARCHITECTURE.md, docs/ROADMAP.md (referenced in README)" — these are mentioned in README as guides. I can reference them as documents of the snapshot.

I should avoid inventing specific URLs? The README has links to github.com/OppaAI/Aidon, deepwiki, etc. I can reference the Aidon repository and its documents. That's descriptive.

The title: a top-level heading naming the paper. Something like "Aidon: Safe, Verifiable Goal Execution for Autonomous AI Agents" or "Aidon: A Safe, Verifiable Goal-Execution Agent for Autonomous Agents". Let's make it clear: "Aidon: Safe, Verifiable Goal Execution for Autonomous AI Agents".

Abstract: 100–300 words. Describe what Aidon is, what it does, how it works. Based on snapshot: Aidon is an autonomous AI agent for safe, verifiable goal execution. It accepts goals in natural language from chat, WhatsApp, Slack, or CLI, interviews the user to fill missing details, plans steps as a DAG with dependencies, deliverables, and acceptance criteria, executes in a sandboxed isolated workdir with crash-resume checkpoints, requires human approval before any live action, verifies deliverables by code, repairs failed steps (up to 3 attempts), and learns by persisting DAGs and trusted skills. It uses a model client abstraction with Meta Model API (Muse Spark reasoning, etc.) and supporting stack (Ollama Llama front-end, Clef 9B decision routing, EmbeddingGemma embeddings with SQLite+FAISS/Qdrant memory, Modal sandbox, etc.). Keep within 100–300 words.

Introduction: problem — people want to use AI to accomplish complex tasks but don't know how to write effective prompts or guide AI through necessary steps; Aidon aims to let AI itself figure out the workflow to complete the user's goal, while minimizing time and tokens. Contribution: Aidon bridges gap by enabling natural language goals, agent planning, capability growth, human-in-the-loop decision, and DAG workflow learning. Also mention it's a safe, verifiable goal-execution agent.

Related work: brief, honest, general, no invented citations. I can discuss related approaches to autonomous agents: (a) agents that plan structured workflows (e.g., planning graphs/DAGs) to coordinate multi-step tasks; (b) agents that execute tools in isolated sandboxes for safety; (c) agents with human approval gates to enforce safety constraints; (d) agents that learn and adapt past successful workflows to reduce repeated planning. I can say these approaches are related, but Aidon integrates them into a unified goal-execution pipeline with verification and learning. Avoid naming specific papers. Maybe mention "related work on autonomous agents includes structured planning, sandboxed tool execution, and human-in-the-loop approval; this paper presents Aidon as an integrated..." That's safe.

Method / Architecture: detailed pipeline. I'll structure as sections: "Pipeline Overview", "Model and Runtime Abstractions", "Goal-Execution Pipeline", maybe "Supporting Infrastructure". But the requirement says "Method / Architecture: the goal-execution pipeline, described in order, from the user's goal to completion. Every step of the flow should appear." So I'll have a subsection "Goal-Execution Pipeline (from user goal to completion)" with numbered steps matching README. Then maybe "Architecture and Supporting Components" describing the supporting stack. That's fine.

Steps:
1. Goal intake and mode selection: user gives goal in plain natural language via chat, WhatsApp, Slack, or CLI. Aidon selects a mode: Plan mode is default; Ask mode runs a guided interview that turns chat answers into a verified spec; an attached spec sheet can provide requirements; Execute mode runs without interview.
2. Interview and spec verification (when needed): InterviewRunner interviews the user to fill missing details, producing a verified Spec (Markdown sheet with placeholders, budget parsing, verification). This ensures the goal is fully specified before planning.
3. Research and recall: web search (Tavily or SearXNG) and YouTube search; hybrid recall over past episodes, knowledge base, and facts; facts are included only if a source excerpt contains them. This grounds planning in real sources.
4. Planning: PlanningMixin constructs the plan: steps, deliverables, acceptance criteria, as a DAG of steps with dependencies, so the agent knows what depends on what and what "done" means for each step. Research replanning can update the plan using research context and failure lessons. The DAG is edited adaptively by task, not merely a tool list.
5. Recall and adapt past workflows: after successful runs, eligible DAGs are saved to a file-based DAG library (DagStore). For new goals, Aidon can recall and adapt saved workflows (adapt_dag, adapt_tools_skills, adapt_experience) instead of blind replay, reducing repeated planning.
6. Sandbox execution: the DAG is executed by DAGExecutor in a sandbox (Modal Sandbox, Docker, subprocess, or VM over SSH) with an isolated workdir, resource limits, crash-resume checkpoints; tools are sandbox tools executed directly by the loop, with versioned writes. Failed steps are repaired, at most 3 attempts (MAX_ATTEMPTS / MAX_PLAN_REPAIRS). An optional model second opinion on verification is off by default.
7. Approval (human in the loop): every consequential action passes through the ApprovalGate before it goes live; the gate presents a decision card and fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack.
8. Verification: after execution, the verifier checks deliverables against acceptance criteria (budget currency, exact content, shopping items, etc.) by reading evidence rather than trusting assertions; optional model verifier can provide a second opinion.
9. Live execution and rollback: only approved actions are executed live; on failure, rollback occurs; failed steps are repaired (at most 3 attempts).
10. Learning: the successful DAG and new skills are persisted (DagStore learn, skill lifecycle candidate → validated → trusted), so the next similar goal reuses and adapts, saving tokens and calls. An idle learn cycle consolidates the skill library; a governor caps calls, tokens, and learns with fail-closed limits.

Then "Supporting infrastructure" describing: model client abstraction (MetaModelAPIClient for Meta Model API — Muse Spark reasoning, Muse Image, Muse Voice Transcribe, SAM segmentation, Fish Audio TTS; Llama 3.2 via Ollama front-end; Clef 9B decision model; EmbeddingGemma 2 embeddings), memory (SQLite+FAISS or Qdrant with EmbeddingGemma, hybrid search, entity graph, KB, experience, redaction), sandbox and execution (Modal/Docker/Bubblewrap/SSH, resource limits, isolated workdir), tools and plugins (ToolRegistry, PluginRegistry with manifest, sandbox testing, scanning for unsafe patterns, adoption on approval, trusted skill lifecycle), interface (WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control), social (one-way social publishing, Threads/Instagram, YouTube search/transcripts/uploads), and system (config, runtime, main entry). Also note no central Aidon-hosted service; keys in local configuration.

Evaluation: capability-oriented, no numbers. I'll state explicitly that the snapshot contains no benchmark measurements, so no accuracy/speed/token figures are reported. Then describe what Aidon can do: it can accept natural-language goals from multiple interfaces, interview to verified specs, research with sources, plan into DAGs, execute in sandboxed isolated workdirs with crash-resume checkpoints, require human approval before live actions, verify deliverables by code, repair failed steps up to 3 attempts, and persist learned workflows and skills. It supports optional image generation/editing, speech-to-text, segmentation, TTS, social publishing, email, GitHub, etc., through configured integrations. It has a file-based DAG library for recall and adaptation. I should be careful not to overstate: e.g., "can do" grounded in snapshot capabilities. Mention that some integrations require their own configuration (Tavily/SearXNG, YouTube Data API, Gmail API, Slack API, Playwright MCP, Three.js/three-vrm, FFmpeg/Pillow). That's in snapshot.

Limitations: as above. Need to be grounded. E.g.:
- Aidon is still experimental and was built during a 10-day hackathon; not all planned agentic capabilities are implemented.
- Future items listed in roadmap are not yet built: procedural 3D game-asset generation (primitives exist but no usable mesh for arbitrary objects), dedicated live toolset (individual live tools exist but dedicated subsystem not yet), stronger sandbox backend (spike only, bubblewrap default), deterministic plan validation (not yet), biological simulation layer with Fruit fly connectome (exploratory).
- No central Aidon-hosted service; requires local setup; keys remain in local Aidon configuration; some integrations require their own configuration/credentials.
- Model dependencies (Meta Model API via Baseten, Ollama for Llama 3.2, Clef via Modal, EmbeddingGemma local, etc.) mean performance and cost depend on those providers and configuration.
- Approval gate and fail-closed policy constrain autonomy; sandbox execution requires a configured backend.
- The snapshot does not include quantitative performance or benchmark results, so capabilities are not assessed against measured performance.
- Components continue to be tested as features are added.

Conclusion: short summary: Aidon is a safe, verifiable goal-execution agent that unifies natural-language goal intake, interactive spec verification, source-grounded research, DAG planning, sandboxed execution with crash-resume repair, human approval, code verification, and learning of workflows and skills. It provides a foundation for autonomous agents while keeping human control and safety constraints. Note it's under development.

References: descriptive. I'll list:
1. OppaAI/Aidon repository (commit 5ecbbdec, 2026-11-04) — README, feature description, supporting stack, layout, future roadmap.
2. Aidon README (snapshot) — four capabilities, model stack, quickstart, layout, future items.
3. Aidon source tree (src/, vendor/static excluded) — module grouping and file list.
4. Aidon core structure (v1 snapshot — signatures, no bodies) — key modules: src/system/main.py, src/system/model_client.py, src/system/config.py, src/system/runtime.py, src/agentic/loop.py, src/agentic/spec.py, src/agentic/dag.py, src/agentic/verify.py, src/agentic/dag_executor.py, src/capabilities/sandbox.py, src/capabilities/tools.py, src/capabilities/plugins.py, src/capabilities/skill_lifecycle.py, src/memory/memory.py, src/memory/stores.py, src/interface/approval.py, etc.
5. Aidon documents referenced in README: docs/FEATURES.md, docs/INSTALLATION.md, docs/CONFIGURATION.md, docs/USAGE.md, docs/SECURITY.md, docs/ARCHITECTURE.md, docs/ROADMAP.md — architecture, security boundaries, run order, storage, trust boundaries.

That's descriptive, no fake citations.

Now I need to ensure the paper is a single Markdown file, with no markdown fences around it? The instruction says "Return ONLY the Markdown file contents, no markdown fences, no commentary." So I should output the Markdown content directly, starting with the title heading, etc. No triple backticks. So just the raw Markdown.

Let me draft the paper carefully, keeping it coherent and grounded.

Title: "Aidon: Safe, Verifiable Goal Execution for Autonomous AI Agents"

Abstract (100–300 words):
"Aidon is an autonomous AI agent designed for safe, verifiable goal execution. It accepts a user's goal in plain natural language from chat, WhatsApp, Slack, or the command line, selects an execution mode (Plan, Ask, or Execute), and drives the agent from goal to completion. When needed, Aidon interviews the user to produce a verified specification, grounds planning in web and YouTube research with source-based facts, and constructs a plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria. The agent executes the plan in an isolated sandbox with crash-resume checkpoints, requires human approval before any live action, verifies deliverables by code rather than by assertion, and repairs failed steps up to three attempts. After successful runs, eligible workflows are saved to a file-based DAG library and can be recalled and adapted to similar goals, reducing repeated planning. A supporting stack—including Meta Model API reasoning (Muse Spark Open), local Ollama Llama 3.2 front-end, Clef 9B decision routing, EmbeddingGemma 2 embeddings with SQLite+FAISS or Qdrant memory, Modal sandboxes, and Fish Audio TTS—provides the model, memory, decision, and execution capabilities. Aidon is still experimental and was built during a 10-day hackathon, so its capabilities are described here from the pinned snapshot only."

That's about 200 words. Good.

Introduction:
- Problem: Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through necessary steps. Aidon aims to bridge this gap by letting the agent itself figure out the workflow to complete the user's goal, while minimizing time and token usage.
- Contribution: Aidon provides a safe, verifiable goal-execution pipeline that unifies natural-language goal intake, interactive spec verification, source-grounded research, DAG-based planning, sandboxed execution with crash-resume repair, human-in-the-loop approval, code-based verification, and learning of workflows and skills. It also provides a structured supporting stack (model clients, memory, sandbox, tools/plugins, interface) to execute the pipeline.
- Note: Aidon is experimental, built during a 10-day hackathon, and not all planned capabilities are implemented; the paper describes the pinned snapshot.

Related work:
- Related work on autonomous agents spans several directions: agents that plan structured workflows to coordinate multi-step tasks, agents that execute tools in isolated sandboxes for safety, agents with human approval gates to enforce safety, and agents that learn and adapt past successful runs to reduce repeated planning.
- Aidon integrates these into a unified goal-execution pipeline: it plans as a DAG, executes in a sandboxed isolated workdir with crash-resume checkpoints, requires human approval before live actions, verifies deliverables by code, and persists learned DAGs and trusted skills. This paper describes Aidon as an integrated approach within that landscape; no specific prior systems are assumed or cited here.

Method / Architecture:
- "Pipeline Overview" and "Goal-Execution Pipeline" and "Supporting Infrastructure".

Pipeline steps as above.

Supporting Infrastructure: describe the stack.

Evaluation:
- "The snapshot does not include benchmark measurements, accuracy figures, or speed claims. Therefore, this paper evaluates Aidon capability-wise, describing what the pinned snapshot supports, and explicitly notes the absence of quantitative performance evidence."
- List capabilities: natural-language goal intake across interfaces; mode selection (Plan default, Ask interview to verified spec, Execute); interview and spec verification (Spec model, Markdown sheet parsing, budget parsing, verification); research with sources (web search, YouTube, hybrid recall over memory episodes/knowledge, facts only if source excerpt contains them); planning as DAG with dependencies/deliverables/criteria; DAG library for recall and adaptation; sandbox execution with isolated workdir, resource limits, crash-resume checkpoints; tool execution in sandbox; human approval gate with fail-closed timeout and messaging approvals; verification by code (deliverable/criterion checks, optional model verifier); live execution with rollback and repair up to 3 attempts; learning of DAGs and skills with candidate→validated→trusted lifecycle; governor caps; supporting model stack; optional integrations (image, ASR, TTS, segmentation, social, email, GitHub, etc.).
- Note that some integrations require their own configuration.

Limitations:
- As above.

Conclusion:
- Short summary.

References:
- Descriptive.

Let me write it out in full, being careful to not invent anything. I'll use the exact component names from the snapshot where appropriate.

I need to be careful about the "related work" not inventing citations. I'll avoid naming papers. I can mention "structured planning graphs", "sandboxed tool execution", "human-in-the-loop approval", "workflow adaptation" as general approaches, not as citations. That's fine.

Also, the user said "Do not describe any other system (no AuRoRA, CNC, TIC, HRM — those are separate systems, not part of Aidon)." So I must not mention those. I won't.

Now, let me draft the full markdown.

I'll structure with headings:

# Aidon: Safe, Verifiable Goal Execution for Autonomous AI Agents

## Abstract

## Introduction

## Related Work

## Method and Architecture

### Pipeline Overview

### Goal-Execution Pipeline (from user goal to completion)

#### 1. Goal intake and mode selection
#### 2. Interview and spec verification (when required)
#### 3. Research and recall
#### 4. Planning
#### 5. Recall and adaptation of past workflows
#### 6. Sandbox execution with crash-resume checkpoints
#### 7. Human approval before live action
#### 8. Verification of deliverables
#### 9. Live execution, rollback, and repair
#### 10. Learning: persisting DAGs and trusted skills

### Supporting Infrastructure

#### Model clients and reasoning
#### Memory and knowledge framework
#### Sandbox, execution, and tools/plugins
#### Interfaces, messaging, and run control
#### Social and optional integrations

## Evaluation

## Limitations

## Conclusion

## References

That's good. Let me write each section.

Abstract word count check: I'll aim for ~180 words.

Let me write:

# Aidon: Safe, Verifiable Goal Execution for Autonomous AI Agents

## Abstract

Aidon is an autonomous AI agent for safe, verifiable goal execution. It accepts a user's goal in plain natural language from chat, WhatsApp, Slack, or the command line, selects an execution mode—Plan mode is the default, Ask mode runs a guided interview that produces a verified specification, and Execute mode runs without an interview—and drives the agent from goal to completion. When required, Aidon interviews the user to fill missing details and produces a verified specification, grounds planning in web and YouTube research with source-based facts, and constructs the plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria. The plan is executed in an isolated sandbox with crash-resume checkpoints; every consequential action requires human approval before it goes live, deliverables are verified by code rather than by assertion, and failed steps are repaired up to three attempts. After successful runs, eligible workflows are saved to a file-based DAG library and can be recalled and adapted to similar goals, reducing repeated planning. A supporting stack—including Meta Model API reasoning (Muse Spark Open), local Ollama Llama 3.2 front-end chat, Clef 9B decision routing, EmbeddingGemma 2 embeddings with SQLite+FAISS or Qdrant memory, Modal sandboxes, and Fish Audio TTS—provides the model, memory, decision, and execution capabilities. Aidon is still experimental and was built during a 10-day hackathon; this paper describes its capabilities from the pinned snapshot only.

Word count: let me estimate. About 230 words. Good, within 100–300.

## Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI agent through the necessary steps. Aidon addresses this gap by letting the agent itself figure out the workflow needed to complete the user's goal, while using as little time and tokens as possible. It enables users to express goals in natural language, with the agent planning, building the capabilities it needs, and validating its work.

Aidon is a safe, verifiable goal-execution agent. Its contribution is a unified goal-execution pipeline that combines natural-language goal intake, interactive specification verification, source-grounded research, DAG-based planning, sandboxed execution with crash-resume repair, human-in-the-loop approval, code-based verification, and learning of past workflows and skills. On top of this pipeline, Aidon provides a structured supporting stack of model clients, memory, sandboxes, tools and plugins, interfaces, and social/integration components.

Aidon is still experimental and was written from scratch during a 10-day hackathon (October 26–November 4, 2026); not all planned agentic capabilities are implemented. This paper describes Aidon based solely on the pinned snapshot (commit 5ecbbdec, 2026-11-04), and it does not report any benchmark measurements.

## Related Work

Related work on autonomous agents spans several related directions. Agents that plan structured workflows coordinate multi-step tasks by encoding dependencies and completion criteria in a graph. Agents that execute tools in isolated sandboxes add safety by confining execution to a controlled workdir with resource limits. Agents with human approval gates enforce safety constraints by requiring decision before any live action, often with fail-closed behavior on timeout. Agents that learn from past successful runs adapt their planning and tool usage to similar goals, reducing repeated planning work.

Aidon integrates these directions into a single goal-execution pipeline: it plans as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria; executes in an isolated sandbox with crash-resume checkpoints; requires human approval before any live action; verifies deliverables by code; and persists and adapts successful workflows and trusted skills. This paper presents Aidon as an integrated approach within this landscape, without assuming or citing specific prior systems.

## Method and Architecture

### Pipeline Overview

Aidon's goal-execution pipeline proceeds from a natural-language goal to completed, verified work, through mode selection, specification verification, research and recall, planning, sandboxed execution, human approval, verification, live execution, and learning. The pipeline is supported by a model client abstraction, a memory/knowledge framework, a sandbox and tool/plugin system, and interface components for WebUI, messaging, and run control.

### Goal-Execution Pipeline (from user goal to completion)

1. **Goal intake and mode selection.** The user gives a goal in plain natural language, via chat, WhatsApp, Slack, or the command line. Aidon chooses a mode: Plan mode is the default; Ask mode runs a guided interview that turns chat answers into a verified spec; an attached spec sheet can also provide the requirements, or the goal can run straight through in Execute mode.

2. **Interview and spec verification (when required).** When the goal needs clarification, Aidon interviews the user to fill in missing details, producing a verified Spec. The spec model supports a Markdown sheet with placeholders, budget parsing, and verification; the conversation can also be prefilled from the user's previous conversation. This ensures the goal is fully specified before planning.

3. **Research and recall.** Aidon performs web search (Tavily or SearXNG) and YouTube search, and performs hybrid recall over past episodes, the knowledge base, and facts. Facts are included only if a source excerpt contains them, so planning is grounded in real sources rather than model assertions.

4. **Planning.** Planning constructs the plan as a set of steps, deliverables, and acceptance criteria, represented as a directed acyclic graph of steps with dependencies. This representation lets the agent know what depends on what and what "done" means for each step. Planning can use research context and failure lessons to replan, and can fall back to an image-edit plan when the goal involves image editing. The DAG is edited adaptively by task, not merely by tool list.

5. **Recall and adaptation of past workflows.** After successful runs, eligible workflows are saved to a file-based DAG library (DagStore). For a new goal, Aidon can recall saved DAGs and adapt them to the new goal—generalizing nodes, instantiating templates, and adapting tools and skills—instead of blindly replaying a saved workflow. This reduces repeated planning work over time.

6. **Sandbox execution with crash-resume checkpoints.** The plan is executed by a DAG executor in a sandbox (Modal Sandbox, Docker, subprocess, or a VM over SSH), with an isolated workdir, resource limits, and crash-resume checkpoints. Tools are sandbox tools that execute directly in the sandbox. Failed steps are repaired, with a maximum of 3 attempts (MAX_ATTEMPTS / MAX_PLAN_REPAIRS). An optional model second opinion on verification is off by default.

7. **Human approval before live action.** Every consequential action passes through an approval gate before it goes live. The gate presents a decision card and fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack, keeping the human in the loop.

8. **Verification of deliverables.** After execution, the verifier checks deliverables against the acceptance criteria, including budget currency, exact content requirements, and shopping items, by reading the evidence rather than trusting assertions. An optional model verifier can provide a second opinion.

9. **Live execution, rollback, and repair.** Only actions that were approved are executed live. On failure, rollback occurs, and failed steps are repaired—at most 3 attempts—before the goal is considered complete.

10. **Learning: persisting DAGs and trusted skills.** The successful DAG and any new skills are persisted. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts. A file-based skill library and idle learn cycle consolidate skills; a governor caps calls, tokens, and learns with fail-closed limits. The persisted DAG and trusted skills are recalled and adapted for the next similar goal, saving tokens and calls.

### Supporting Infrastructure

Aidon's pipeline is backed by a supporting stack:

- **Model clients and reasoning.** A model client abstraction supports any model behind one interface. MetaModelAPIClient uses the Meta Model API for the main agentic reasoning (Muse Spark Open via Baseten), optional image generation/editing (Muse Image 1.0), speech-to-text (Muse Voice Transcribe), segmentation (SAM), and TTS (Fish Audio), with generation approval-gated and credit-aware. Llama 3.2 is served locally through Ollama for the front-end chat experience, with the model choice configurable. A Clef 9B decision model handles compact routing and ranking decisions, including intent routing and workflow selection. EmbeddingGemma 2 embeddings (via Sentence Transformers and PyTorch) turn text and images into dense vectors.
- **Memory and knowledge framework.** Memory stores points with embeddings and optional keyword/sparse vectors, using SQLite+FAISS or Qdrant, with automatic backend selection and an optional FastEmbed/SPLADE sparse extension. It supports application records, entity graph, knowledge base, experiences, episodic recall, conversation context, and redaction. A hybrid search ranks dense and sparse results.
- **Sandbox, execution, and tools/plugins.** The sandbox runs a command in an isolated workdir with resource limits; tools are sandbox tools that execute directly in the sandbox, with versioned writes. A plugin system provides tool, skill, and plugin directories with manifests and modules; plugins are tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which their tools are usable immediately in the current run and every later goal. Skills follow the candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Interfaces, messaging, and run control.** The interface provides WebUI, messaging (chat, WhatsApp, Slack), v1 API, MCP, triggers, scheduler, approval, and run control. The CLI entry point runs the goal loop and supports conversational command-line chat.
- **Social and optional integrations.** Aidon supports one-way social publishing (Threads and Instagram), YouTube search, metadata, and transcripts; optional integrations include web search (Tavily or SearXNG), YouTube Data API, Gmail API, Slack API, Playwright MCP, Three.js and three-vrm for an optional 3D avatar viewer, and FFmpeg and Pillow for video and image processing. These integrations require their own local configuration or credentials when used.
- **No central hosted service.** Aidon has no central Aidon-hosted service: the app and WebUI run on the user's own computer or server, keys remain in the local Aidon configuration, and the configured sandbox workdir is sent to Modal only when Modal is selected.

## Evaluation

The pinned snapshot does not include any benchmark measurements, accuracy figures, or speed claims. Therefore, this paper evaluates Aidon capability-wise: it describes what Aidon can do based solely on the snapshot, and explicitly notes the absence of quantitative performance evidence.

From the snapshot, Aidon can:

- Accept a goal in plain natural language from chat, WhatsApp, Slack, or the command line, and select an execution mode (Plan, Ask, or Execute).
- Interview the user to produce a verified specification, or accept an attached spec sheet, before planning.
- Research with web search and YouTube, and recall hybrid facts from past episodes, knowledge, and facts only when a source excerpt contains them.
- Plan goals as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria.
- Recall and adapt saved workflows to similar goals, reducing repeated planning.
- Execute plans in an isolated sandbox (Modal, Docker, subprocess, or VM over SSH) with crash-resume checkpoints, and repair failed steps up to three attempts.
- Require human approval before any live action, with a fail-closed approval gate and messaging-based approvals (approve/reject on WhatsApp or Slack).
- Verify deliverables by code against acceptance criteria, with an optional model second opinion.
- Persist successful DAGs and trusted skills, following a candidate → validated → trusted skill lifecycle.
- Support optional capabilities through configured integrations: image generation/editing, speech-to-text, segmentation, TTS, social publishing, email, GitHub, and browser automation (Playwright MCP), with some integrations requiring their own configuration.

No accuracy, speed, or token-efficiency figures are reported here because the snapshot contains none.

## Limitations

Aidon is still experimental and was built during a 10-day hackathon; not all planned agentic capabilities are implemented. The following limitations are grounded in the pinned snapshot:

- **Unfinished future features.** The roadmap lists several post-hackathon items that are not yet built: procedural 3D game-asset generation (only primitives exist, but no usable mesh for arbitrary objects); a dedicated live toolset (individual live tools exist, but a dedicated live toolset subsystem does not yet); a stronger sandbox backend (a Tier-2 backend behind the isolation seam exists only as a spike, with bubblewrap staying default); deterministic plan validation (a canonical plan format and cross-file validator do not yet exist); and a biological simulation layer with a Fruit fly connectome (exploratory only).
- **No quantitative performance evidence.** The snapshot provides no benchmark measurements, so Aidon's capabilities are not assessed against measured performance.
- **Configuration and hosting dependence.** Aidon has no central Aidon-hosted service; it requires a local setup, with keys remaining in the local Aidon configuration. Some supporting integrations (web search, YouTube, Gmail, Slack, Playwright MCP, 3D viewer, FFmpeg/Pillow) require their own local configuration or credentials. Model and sandbox availability depend on the configured providers (Baseten, Ollama, Modal, etc.).
- **Approval and sandbox constraints.** The human approval gate and fail-closed policy constrain the agent's autonomy, and live execution requires a configured sandbox backend.
- **Active development.** Components continue to be tested as more features are added and deployed, so the snapshot may evolve beyond the pinned commit.

## Conclusion

Aidon is an autonomous AI agent for safe, verifiable goal execution. It unifies natural-language goal intake, interactive specification verification, source-grounded research, DAG-based planning, sandboxed execution with crash-resume repair, human approval, code-based verification, and learning of workflows and skills. By keeping human control and safety constraints while letting the agent plan, execute, verify, and adapt, Aidon bridges the gap between people wanting to accomplish complex tasks and the difficulty of writing effective prompts or guiding an AI through the necessary steps. It is still experimental, built during a 10-day hackathon, and its capabilities are described from the pinned snapshot only.

## References

- **Aidon repository (commit 5ecbbdec, 2026-11-04):** README, feature description, model stack, quickstart, layout, and future roadmap.
- **Aidon README (snapshot):** describes the four hackathon capabilities (human-language and interview input, tool/skill creation, human-in-the-loop decision, DAG workflow generation), the Meta model and supporting stack, the source layout, and the post-hackathon roadmap.
- **Aidon source tree (src/, vendor/static excluded):** the module grouping and file list, including `src/system/`, `src/agentic/`, `src/capabilities/`, `src/interface/`, `src/memory/`, `src/social/`, and the `docker/` and `compose.yaml` files.
- **Aidon core structure (v1 snapshot — signatures, no bodies):** key module signatures for `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/spec.py`, `src/agentic/dag.py`, `src/agentic/verify.py`, `src/agentic/dag_executor.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/interface/approval.py`, and related modules.
- **Aidon documents (referenced in the README):** `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`, which document the features, installation, configuration, usage, security boundaries, architecture, and roadmap.

That looks good. Let me check for any invented components: I used component names from snapshot: MetaModelAPIClient, Muse Spark Open, Muse Image 1.0, Muse Voice Transcribe, SAM, Fish Audio, Llama 3.2, Ollama, Clef 9B, EmbeddingGemma 2, SQLite+FAISS/Qdrant, FastEmbed/SPLADE, Modal, Bubblewrap, Docker, SSH, Tavily/SearXNG, YouTube Data API, Gmail API, Slack API, Playwright MCP, Three.js, three-vrm, FFmpeg, Pillow, WebUI, v1 API, MCP, triggers, scheduler, approval, run control, DagStore, DAGNode, DAG, ToolRegistry, PluginRegistry, LifecycleStore, Governor, Spec, InterviewRunner, PlanningMixin, DAGExecutor, Sandbox, ApprovalGate, Memory, stores, etc. All grounded.

I mentioned "MAX_ATTEMPTS / MAX_PLAN_REPAIRS" and "3 attempts" — grounded in snapshot (MAX_ATTEMPTS, MAX_PLAN_REPAIRS, at most 3 attempts). Good.

I mentioned "Fail-closed approval gate" and "fail-closed on timeout" — grounded.

I mentioned "approve/reject on WhatsApp or Slack" — grounded.

I mentioned "candidate → validated → trusted" — grounded.

I mentioned "Governor caps calls, tokens, and learns with fail-closed limits" — grounded (Governor with max_calls, max_tokens, max_learns, check, record; fail closed).

I mentioned "idle learn cycle" — grounded (learn_cycle.py: idle self-improvement cycle).

I mentioned "hybrid search ranks dense and sparse results" — grounded (stores.py: _rrf, _hybrid_search, retention_rank).

I mentioned "redaction" — grounded (redaction.py).

I mentioned "entity graph, knowledge base, experiences" — grounded (entity_graph.py, kb.py, experience.py).

I mentioned "versioned writes" — grounded (versioned_writes in main imports, tools, loop). Good.

I mentioned "crash-resume checkpoints" — grounded (dag_executor.py: _checkpoint_key, _dag_fingerprint, _get_checkpoint, _set_checkpoint, _clear_checkpoint, _clear_all_checkpoints, execute, resume, partial_results).

I mentioned "resource limits" — grounded (sandbox.py: _apply_resource_limits, mem_mb, nproc, fsize_mb, cpu_seconds).

I mentioned "isolated workdir" — grounded (sandbox.py: workdir, isolated, _bwrap_argv, _interpreter_exposes).

I mentioned "versioned writes" in tools — grounded.

I mentioned "optional model second opinion off by default" — grounded (model_verifier param in GoalRunner, _model_verifier_wanted, _resolve_model_verifier_mode; README says optional model second opinion, off by default). Good.

I mentioned "optional model verifier" — grounded.

I mentioned "budget currency, exact content, shopping items" — grounded (verify.py: budget_currency_criteria, requested_exact_content_criteria, requested_shopping_item_criteria).

I mentioned "research replanning" — grounded (planning.py: _research_and_replan).

I mentioned "fallback to an image-edit plan when the goal involves image editing" — grounded (_is_image_edit_goal, _fallback_image_edit_plan). Good.

I mentioned "adapt_dag, adapt_tools_skills, adapt_experience" — grounded (adapt.py). Good.

I mentioned "generalizing nodes, instantiating templates, adapting tools and skills" — grounded (generalize_nodes, instantiate_template, adapt_tools_skills). Good.

I mentioned "DAG library file-based" — grounded (dag_store.py). Good.

I mentioned "skill lifecycle candidate → validated → trusted" — grounded (skill_lifecycle.py, plugins.py: _trusted_skill_stems, adoption_gate). Good.

I mentioned "only trusted skills enter plan prompts" — grounded (README). Good.

I mentioned "Tavily or SearXNG for web search" — grounded (README supporting stack). Good.

I mentioned "YouTube Data API, Gmail API, Slack API" — grounded. Good.

I mentioned "Playwright MCP" — grounded. Good.

I mentioned "Three.js and three-vrm for optional 3D avatar viewer" — grounded. Good.

I mentioned "FFmpeg and Pillow" — grounded. Good.

I mentioned "one-way social publishing (Threads and Instagram)" — grounded (social.py). Good.

I mentioned "YouTube search, metadata, and transcripts" — grounded (youtube.py, youtube_transcript.py, youtube_upload.py). Good.

I mentioned "Muse Image 1.0 generation/editing, approval-gated and credit-aware" — grounded (README: generation approval-gated and credit-aware). Good.

I mentioned "Fish Audio TTS" — grounded. Good.

I mentioned "SAM segmentation" — grounded (sams.py, sam.py). Good.

I mentioned "Muse Voice Transcribe speech-to-text" — grounded. Good.

I mentioned "Llama 3.2 served through local Ollama for front-end chat" — grounded. Good.

I mentioned "Clef 9B decision model handles compact routing and ranking decisions, including intent routing and workflow selection" — grounded (clef_client.py, clef_dag.py, clef_router.py, clef_validate.py, clef_recovery.py; README: decision model Clef 9B handles compact routing and ranking decisions, including intent routing and workflow selection). Good.

I mentioned "EmbeddingGemma 2 via Sentence Transformers and PyTorch" — grounded (README supporting stack). Good.

I mentioned "SQLite+FAISS or Qdrant, automatic backend selection, optional FastEmbed/SPLADE sparse, keyword vectors when not enabled" — grounded (README supporting stack). I said "with automatic backend selection and an optional FastEmbed/SPLADE sparse extension" — good.

I mentioned "redaction" — grounded (redaction.py). Good.

I mentioned "application records, entity graph, knowledge base, experiences, episodic recall, conversation context" — grounded (memory modules). Good.

I mentioned "hybrid search ranks dense and sparse results" — grounded. Good.

I mentioned "no central Aidon-hosted service; app and WebUI run on user's own computer or server, keys remain in local Aidon configuration; configured sandbox workdir sent to Modal when selected" — grounded (README supporting stack). Good.

I mentioned "CLI entry point runs the goal loop and supports conversational command-line chat" — grounded (main.py imports GoalRunner, format_run_stats; README quickstart: ./launch.sh --cli conversational command-line chat). Good.

I mentioned "interface provides WebUI, messaging (chat, WhatsApp, Slack), v1 API, MCP, triggers, scheduler, approval, and run control" — grounded (interface files list). Good.

I mentioned "social and optional integrations" — grounded. Good.

I mentioned "not all planned agentic capabilities are implemented" — grounded (README note). Good.

I mentioned "10-day hackathon October 26–November 4, 2026" — grounded (README). Good.

I mentioned "commit 5ecbbdec, 2026-11-04" — grounded (pinned snapshot). Good.

I mentioned "status experimental" — grounded (badge Status experimental). Good.

I mentioned "four hackathon capabilities" — grounded (README). Good.

I mentioned "plan mode default, Ask mode, Execute mode" — grounded (README). Good.

I mentioned "attached spec sheet can provide requirements" — grounded. Good.

I mentioned "Execute mode runs without interview" — grounded? README says "an attached spec sheet can also provide the requirements, or run straight through in Execute mode." So Execute mode runs straight through. Good.

I mentioned "conversation can be prefilled from user's previous conversation" — grounded? InterviewRunner has _prefill(spec, previous), start_from_message(message, ask, approve, use_memory). Yes, prefill exists. Good.

I mentioned "budget parsing" — grounded (spec.py: _parse_budget, SPEC_SHEET_TEMPLATE). Good.

I mentioned "Markdown sheet with placeholders, budget parsing, and verification" — grounded (spec.py: PLACEHOLDERS, SPEC_SHEET_TEMPLATE, _parse_budget, parse_spec_sheet, verify). Good.

I mentioned "research and recall: web search and YouTube, hybrid recall over past episodes, knowledge, and facts" — grounded (README: web search and YouTube, plus hybrid recall over past episodes and knowledge, facts only if source excerpt contains them; research.py Researcher with cache; memory recall_both). Good.

I mentioned "planning can use research context and failure lessons to replan" — grounded (planning.py: _research_and_replan, _failure_lessons_note, research_context, failure_context). Good.

I mentioned "DAG is edited adaptively by task, not merely by tool list" — grounded (dag.py: _adaptive DAG, edits its own workflow, by task, not by tool list). Good.

I mentioned "DAGExecutor executes in sandbox with isolated workdir, resource limits, crash-resume checkpoints" — grounded. Good.

I mentioned "tools are sandbox tools that execute directly in the sandbox, with versioned writes" — grounded (tools.py: ToolRegistry, versioned_writes; README: sandbox-testing tools; versioned_writes in main imports). Good.

I mentioned "plugin system: tool, skill, and plugin directories with manifests and modules; tested in sandbox first, scanned for unsafe patterns, adopted only on human approval, after which tools usable immediately in current run and every later goal" — grounded (plugins.py, README). Good.

I mentioned "skill lifecycle candidate → validated → trusted" — grounded. Good.

I mentioned "Governor caps calls, tokens, and learns with fail-closed limits" — grounded. Good.

I mentioned "idle learn cycle consolidates skills" — grounded (learn_cycle.py: idle self-improvement cycle). Good.

I mentioned "file-based skill library" — grounded (skill_lifecycle.py LifecycleStore, file-based caps in governor). Good.

I mentioned "DagStore file-based DAG library for WebUI DAG editor" — grounded (dag_store.py). Good.

I mentioned "WebUI DAG editor" — grounded? README mentions DAG graph generation of workflows; dag_store.py says "for the WebUI DAG editor". Good.

I mentioned "v1 API, MCP" — grounded (interface files). Good.

I mentioned "triggers, scheduler" — grounded (interface files: triggers.py, scheduler_loop.py). Good.

I mentioned "run control" — grounded (run_control.py). Good.

I mentioned "approval" — grounded (approval.py, preapproval, preapproval_gate). Good.

I mentioned "mode_stops, phrasing, practice, practice_schedule, repl, reply_delivery, report, result_delivery" — not needed.

I think the paper is fully grounded.

Now, check constraints: "No invented components, no invented connections, no invented capabilities. If a component, a step, or a capability is not in the snapshot, do not describe it." I think I only described components in snapshot. I didn't invent connections. Good.

"No invented benchmark numbers, accuracy figures, or speed claims." I explicitly state no benchmark numbers. Good.

"Do not describe any other system (no AuRoRA, CNC, TIC, HRM)." I didn't. Good.

"Keep it a single file." Yes.

"Return ONLY the Markdown file contents, no markdown fences, no commentary." So I will output the raw markdown, no triple backticks. Good.

Now, let me refine the wording to be more paper-like and ensure no issues. The abstract should be 100–300 words. Let me count the abstract words:

"Aidon is an autonomous AI agent for safe, verifiable goal execution. It accepts a user's goal in plain natural language from chat, WhatsApp, Slack, or the command line, selects an execution mode—Plan mode is the default, Ask mode runs a guided interview that produces a verified specification, and Execute mode runs without an interview—and drives the agent from goal to completion. When required, Aidon interviews the user to fill missing details and produces a verified specification, grounds planning in web and YouTube research with source-based facts, and constructs the plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria. The plan is executed in an isolated sandbox with crash-resume checkpoints; every consequential action requires human approval before it goes live, deliverables are verified by code rather than by assertion, and failed steps are repaired up to three attempts. After successful runs, eligible workflows are saved to a file-based DAG library and can be recalled and adapted to similar goals, reducing repeated planning. A supporting stack—including Meta Model API reasoning (Muse Spark Open), local Ollama Llama 3.2 front-end, Clef 9B decision routing, EmbeddingGemma 2 embeddings with SQLite+FAISS or Qdrant memory, Modal sandboxes, and Fish Audio TTS—provides the model, memory, decision, and execution capabilities. Aidon is still experimental and was built during a 10-day hackathon; this paper describes its capabilities from the pinned snapshot only."

Word count: Let's count roughly: 
Sentence 1: 13 words
Sentence 2: 42 words
Sentence 3: 45 words
Sentence 4: 40 words
Sentence 5: 30 words
Sentence 6: 22 words
Sentence 7: 25 words
Total ~227 words. Good, within 100–300.

Now, check the introduction: it's fine.

Related work: honest, general, no fake citations. Good.

Method: detailed pipeline, every step. Good.

Evaluation: honest, no numbers. Good.

Limitations: grounded. Good.

Conclusion: short summary. Good.

References: descriptive. Good.

Now, one concern: the user said "Write it as a research paper: title, abstract, introduction, related work, method, evaluation, limitations, conclusion, and references." I have all. Good.

Another concern: "Related work (brief): how Aidon relates to other approaches to autonomous agents — keep it honest and general, do not invent citations to real papers." My related work is brief and general, no citations. Good.

Another concern: "References: descriptive references to the snapshot and its documents (README, TREE, STRUCTURE, the Aidon repository). Do not invent fake citations to real papers, authors, or DOIs." My references are descriptive, referencing the snapshot and documents. Good.

Now, I should ensure the title is a top-level heading (## or #?). The user said "Title (a top-level heading naming the paper)." So use `#` for title. Abstract can be `## Abstract`. That's fine.

Let me also ensure the paper doesn't mention "Aidon" too much, but it's fine.

Let me also check if I accidentally mentioned any other system. I mentioned "Meta Model API" which is part of Aidon. Good. I didn't mention AuRoRA etc. Good.

Now, let me write the final markdown. I'll make sure there are no markdown fences. Just raw content.

Let me also double-check the "Evaluation" section: I said "The pinned snapshot does not include any benchmark measurements, accuracy figures, or speed claims. Therefore, this paper evaluates Aidon capability-wise..." That's honest. Then list capabilities. Then "No accuracy, speed, or token-efficiency figures are reported here because the snapshot contains none." Good.

One more thing: the user said "If the snapshot gives no measurement for something, say so instead of making one up." I did. Good.

Now, let me finalize.

I'll produce the final answer as the markdown content only.</think># Aidon: Safe, Verifiable Goal Execution for Autonomous AI Agents

## Abstract

Aidon is an autonomous AI agent for safe, verifiable goal execution. It accepts a user's goal in plain natural language from chat, WhatsApp, Slack, or the command line, selects an execution mode—Plan mode is the default, Ask mode runs a guided interview that produces a verified specification, and Execute mode runs without an interview—and drives the agent from goal to completion. When required, Aidon interviews the user to fill missing details and produces a verified specification, grounds planning in web and YouTube research with source-based facts, and constructs the plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria. The plan is executed in an isolated sandbox with crash-resume checkpoints; every consequential action requires human approval before it goes live, deliverables are verified by code rather than by assertion, and failed steps are repaired up to three attempts. After successful runs, eligible workflows are saved to a file-based DAG library and can be recalled and adapted to similar goals, reducing repeated planning. A supporting stack—including Meta Model API reasoning (Muse Spark Open), local Ollama Llama 3.2 front-end, Clef 9B decision routing, EmbeddingGemma 2 embeddings with SQLite+FAISS or Qdrant memory, Modal sandboxes, and Fish Audio TTS—provides the model, memory, decision, and execution capabilities. Aidon is still experimental and was built during a 10-day hackathon; this paper describes its capabilities from the pinned snapshot only.

## Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI agent through the necessary steps. Aidon addresses this gap by letting the agent itself figure out the workflow needed to complete the user's goal, while using as little time and tokens as possible. It enables users to express goals in natural language, with the agent planning, building the capabilities it needs, and validating its work.

Aidon is a safe, verifiable goal-execution agent. Its contribution is a unified goal-execution pipeline that combines natural-language goal intake, interactive specification verification, source-grounded research, DAG-based planning, sandboxed execution with crash-resume repair, human-in-the-loop approval, code-based verification, and learning of past workflows and skills. On top of this pipeline, Aidon provides a structured supporting stack of model clients, memory, sandboxes, tools and plugins, interfaces, and social/integration components.

Aidon is still experimental and was written from scratch during a 10-day hackathon (October 26–November 4, 2026); not all planned agentic capabilities are implemented. This paper describes Aidon based solely on the pinned snapshot (commit 5ecbbdec, 2026-11-04), and it does not report any benchmark measurements.

## Related Work

Related work on autonomous agents spans several related directions. Agents that plan structured workflows coordinate multi-step tasks by encoding dependencies and completion criteria in a graph. Agents that execute tools in isolated sandboxes add safety by confining execution to a controlled workdir with resource limits. Agents with human approval gates enforce safety constraints by requiring decision before any live action, often with fail-closed behavior on timeout. Agents that learn from past successful runs adapt their planning and tool usage to similar goals, reducing repeated planning work.

Aidon integrates these directions into a single goal-execution pipeline: it plans as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria; executes in an isolated sandbox with crash-resume checkpoints; requires human approval before any live action; verifies deliverables by code; and persists and adapts successful workflows and trusted skills. This paper presents Aidon as an integrated approach within this landscape, without assuming or citing specific prior systems.

## Method and Architecture

### Pipeline Overview

Aidon's goal-execution pipeline proceeds from a natural-language goal to completed, verified work, through mode selection, specification verification, research and recall, planning, sandboxed execution, human approval, verification, live execution, and learning. The pipeline is supported by a model client abstraction, a memory/knowledge framework, a sandbox and tool/plugin system, and interface components for WebUI, messaging, and run control.

### Goal-Execution Pipeline (from user goal to completion)

1. **Goal intake and mode selection.** The user gives a goal in plain natural language, via chat, WhatsApp, Slack, or the command line. Aidon chooses a mode: Plan mode is the default; Ask mode runs a guided interview that turns chat answers into a verified spec; an attached spec sheet can also provide the requirements, or the goal can run straight through in Execute mode.

2. **Interview and spec verification (when required).** When the goal needs clarification, Aidon interviews the user to fill in missing details, producing a verified Spec. The spec model supports a Markdown sheet with placeholders, budget parsing, and verification; the conversation can also be prefilled from the user's previous conversation. This ensures the goal is fully specified before planning.

3. **Research and recall.** Aidon performs web search (Tavily or SearXNG) and YouTube search, and performs hybrid recall over past episodes, the knowledge base, and facts. Facts are included only if a source excerpt contains them, so planning is grounded in real sources rather than model assertions.

4. **Planning.** Planning constructs the plan as a set of steps, deliverables, and acceptance criteria, represented as a directed acyclic graph of steps with dependencies. This representation lets the agent know what depends on what and what "done" means for each step. Planning can use research context and failure lessons to replan, and can fall back to an image-edit plan when the goal involves image editing. The DAG is edited adaptively by task, not merely by tool list.

5. **Recall and adaptation of past workflows.** After successful runs, eligible workflows are saved to a file-based DAG library (DagStore). For a new goal, Aidon can recall saved DAGs and adapt them to the new goal—generalizing nodes, instantiating templates, and adapting tools and skills—instead of blindly replaying a saved workflow. This reduces repeated planning work over time.

6. **Sandbox execution with crash-resume checkpoints.** The plan is executed by a DAG executor in a sandbox (Modal Sandbox, Docker, subprocess, or a VM over SSH), with an isolated workdir, resource limits, and crash-resume checkpoints. Tools are sandbox tools that execute directly in the sandbox. Failed steps are repaired, with a maximum of 3 attempts (MAX_ATTEMPTS / MAX_PLAN_REPAIRS). An optional model second opinion on verification is off by default.

7. **Human approval before live action.** Every consequential action passes through an approval gate before it goes live. The gate presents a decision card and fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack, keeping the human in the loop.

8. **Verification of deliverables.** After execution, the verifier checks deliverables against the acceptance criteria, including budget currency, exact content requirements, and shopping items, by reading the evidence rather than trusting assertions. An optional model verifier can provide a second opinion.

9. **Live execution, rollback, and repair.** Only actions that were approved are executed live. On failure, rollback occurs, and failed steps are repaired—at most 3 attempts—before the goal is considered complete.

10. **Learning: persisting DAGs and trusted skills.** The successful DAG and any new skills are persisted. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts. A file-based skill library and idle learn cycle consolidate skills; a governor caps calls, tokens, and learns with fail-closed limits. The persisted DAG and trusted skills are recalled and adapted for the next similar goal, saving tokens and calls.

### Supporting Infrastructure

Aidon's pipeline is backed by a supporting stack:

- **Model clients and reasoning.** A model client abstraction supports any model behind one interface. MetaModelAPIClient uses the Meta Model API for the main agentic reasoning (Muse Spark Open via Baseten), optional image generation/editing (Muse Image 1.0), speech-to-text (Muse Voice Transcribe), segmentation (SAM), and TTS (Fish Audio), with generation approval-gated and credit-aware. Llama 3.2 is served locally through Ollama for the front-end chat experience, with the model choice configurable. A Clef 9B decision model handles compact routing and ranking decisions, including intent routing and workflow selection. EmbeddingGemma 2 embeddings (via Sentence Transformers and PyTorch) turn text and images into dense vectors.
- **Memory and knowledge framework.** Memory stores points with embeddings and optional keyword/sparse vectors, using SQLite+FAISS or Qdrant, with automatic backend selection and an optional FastEmbed/SPLADE sparse extension. It supports application records, entity graph, knowledge base, experiences, episodic recall, conversation context, and redaction. A hybrid search ranks dense and sparse results.
- **Sandbox, execution, and tools/plugins.** The sandbox runs a command in an isolated workdir with resource limits; tools are sandbox tools that execute directly in the sandbox, with versioned writes. A plugin system provides tool, skill, and plugin directories with manifests and modules; plugins are tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which their tools are usable immediately in the current run and every later goal. Skills follow the candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Interfaces, messaging, and run control.** The interface provides WebUI, messaging (chat, WhatsApp, Slack), v1 API, MCP, triggers, scheduler, approval, and run control. The CLI entry point runs the goal loop and supports conversational command-line chat.
- **Social and optional integrations.** Aidon supports one-way social publishing (Threads and Instagram), YouTube search, metadata, and transcripts; optional integrations include web search (Tavily or SearXNG), YouTube Data API, Gmail API, Slack API, Playwright MCP, Three.js and three-vrm for an optional 3D avatar viewer, and FFmpeg and Pillow for video and image processing. These integrations require their own local configuration or credentials when used.
- **No central hosted service.** Aidon has no central Aidon-hosted service: the app and WebUI run on the user's own computer or server, keys remain in the local Aidon configuration, and the configured sandbox workdir is sent to Modal only when Modal is selected.

## Evaluation

The pinned snapshot does not include any benchmark measurements, accuracy figures, or speed claims. Therefore, this paper evaluates Aidon capability-wise: it describes what Aidon can do based solely on the snapshot, and explicitly notes the absence of quantitative performance evidence.

From the snapshot, Aidon can:

- Accept a goal in plain natural language from chat, WhatsApp, Slack, or the command line, and select an execution mode (Plan, Ask, or Execute).
- Interview the user to produce a verified specification, or accept an attached spec sheet, before planning.
- Research with web search and YouTube, and recall hybrid facts from past episodes, knowledge, and facts only when a source excerpt contains them.
- Plan goals as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria.
- Recall and adapt saved workflows to similar goals, reducing repeated planning.
- Execute plans in an isolated sandbox (Modal, Docker, subprocess, or VM over SSH) with crash-resume checkpoints, and repair failed steps up to three attempts.
- Require human approval before any live action, with a fail-closed approval gate and messaging-based approvals (approve/reject on WhatsApp or Slack).
- Verify deliverables by code against acceptance criteria, with an optional model second opinion.
- Persist successful DAGs and trusted skills, following a candidate → validated → trusted skill lifecycle.
- Support optional capabilities through configured integrations: image generation/editing, speech-to-text, segmentation, TTS, social publishing, email, GitHub, and browser automation (Playwright MCP), with some integrations requiring their own configuration.

No accuracy, speed, or token-efficiency figures are reported here because the snapshot contains none.

## Limitations

Aidon is still experimental and was built during a 10-day hackathon; not all planned agentic capabilities are implemented. The following limitations are grounded in the pinned snapshot:

- **Unfinished future features.** The roadmap lists several post-hackathon items that are not yet built: procedural 3D game-asset generation (only primitives exist, but no usable mesh for arbitrary objects); a dedicated live toolset (individual live tools exist, but a dedicated live toolset subsystem does not yet); a stronger sandbox backend (a Tier-2 backend behind the isolation seam exists only as a spike, with bubblewrap staying default); deterministic plan validation (a canonical plan format and cross-file validator do not yet exist); and a biological simulation layer with a Fruit fly connectome (exploratory only).
- **No quantitative performance evidence.** The snapshot provides no benchmark measurements, so Aidon's capabilities are not assessed against measured performance.
- **Configuration and hosting dependence.** Aidon has no central Aidon-hosted service; it requires a local setup, with keys remaining in the local Aidon configuration. Some supporting integrations (web search, YouTube, Gmail, Slack, Playwright MCP, 3D viewer, FFmpeg/Pillow) require their own local configuration or credentials. Model and sandbox availability depend on the configured providers (Baseten, Ollama, Modal, etc.).
- **Approval and sandbox constraints.** The human approval gate and fail-closed policy constrain the agent's autonomy, and live execution requires a configured sandbox backend.
- **Active development.** Components continue to be tested as more features are added and deployed, so the snapshot may evolve beyond the pinned commit.

## Conclusion

Aidon is an autonomous AI agent for safe, verifiable goal execution. It unifies natural-language goal intake, interactive specification verification, source-grounded research, DAG-based planning, sandboxed execution with crash-resume repair, human approval, code-based verification, and learning of workflows and skills. By keeping human control and safety constraints while letting the agent plan, execute, verify, and adapt, Aidon bridges the gap between people wanting to accomplish complex tasks and the difficulty of writing effective prompts or guiding an AI through the necessary steps. It is still experimental, built during a 10-day hackathon, and its capabilities are described from the pinned snapshot only.

## References

- **Aidon repository (commit 5ecbbdec, 2026-11-04):** README, feature description, model stack, quickstart, layout, and future roadmap.
- **Aidon README (snapshot):** describes the four hackathon capabilities (human-language and interview input, tool/skill creation, human-in-the-loop decision, DAG workflow generation), the Meta model and supporting stack, the source layout, and the post-hackathon roadmap.
- **Aidon source tree (src/, vendor/static excluded):** the module grouping and file list, including `src/system/`, `src/agentic/`, `src/capabilities/`, `src/interface/`, `src/memory/`, `src/social/`, and the `docker/` and `compose.yaml` files.
- **Aidon core structure (v1 snapshot — signatures, no bodies):** key module signatures for `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/spec.py`, `src/agentic/dag.py`, `src/agentic/verify.py`, `src/agentic/dag_executor.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/interface/approval.py`, and related modules.
- **Aidon documents (referenced in the README):** `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`, which document the features, installation, configuration, usage, security boundaries, architecture, and roadmap.