# Aidon: A Verifiable, Human-Approved Autonomous Agent for Goal Execution

## Abstract

Aidon is an autonomous AI agent designed to take a plain-language goal and execute it end to end: it understands the goal, interviews when details are missing, plans the workflow as a directed acyclic graph (DAG), executes in a sandbox, verifies results with code, and only then asks a human to approve live actions. It is built as a hackathon project (Meta Global AI Developer Hackathon, October 26 – November 4, 2026) and is still under active development. The core design principle is that autonomy never outruns the user's consent: work runs in a sandbox first, is verified by code, only failed steps are repaired (at most 3 attempts), and every consequential action passes through a fail-closed approval gate. Successful workflows are saved as DAGs, and eligible DAGs are recalled and adapted to similar goals over time, reducing repeated planning work. The agent uses Muse Spark Open (via the Baseten API) as the reasoning engine, with Llama 3.2 via Ollama for lightweight front-end chat, EmbeddingGemma 2 for embeddings, SQLite+FAISS (with Qdrant fallback) for memory, and Modal/Docker/subprocess/SSH-VM execution backends. The snapshot provides no benchmark numbers; capabilities are described qualitatively.

## Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this gap by letting the agent itself figure out the workflow needed to complete a user's goal, while using as little time and tokens as possible. The user expresses a goal in natural language — in chat, on WhatsApp or Slack, or on the command line — and Aidon handles the rest: goal understanding, interviewing, planning, sandbox execution, verification, human approval, live execution, and learning.

The project showcases four capabilities:

1. **Human natural-language and interview input** — goals understood in plain language; an interview mode can fill in missing details to produce a verified spec before planning; the same conversation works in chat, WhatsApp, Slack, or the CLI.
2. **Self-growing capabilities** — the agent drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows, including niche tools tailored to a user's own task.
3. **Human-in-the-loop decision** — every consequential action passes through human review and approval before it goes live, with verification and rollback on failure.
4. **DAG graph generation of workflows after successful runs** — plans are represented as DAGs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step; successful workflows are saved and recalled to adapt to similar goals.

The autonomy design is deliberate: nothing unproven goes live. Work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts). The approval card itself fails closed on timeout, and approvals can also be given by replying approve or reject on WhatsApp or Slack.

## Related Work

Autonomous agents in the open literature generally follow a plan–execute–verify pattern: an LLM reasons over a goal, decomposes it into steps, invokes tools, and checks whether the result satisfies the goal. Aidon sits in this family but differs in several ways:

- **Workflow representation.** Aidon represents plans as DAGs of steps with dependencies, deliverables, and acceptance criteria, rather than a loose list. This gives the agent explicit dependency structure and a clear definition of "done" per step.
- **Sandbox-first execution with code verification.** Aidon executes in an isolated workdir (Modal, Docker, subprocess, or a VM over SSH) and verifies results with code, not just model assertions. Verification is evidence-based: the snapshot's `verify.py` extracts text from PDFs, Office documents, and binaries, and checks budget currency criteria, shopping-item criteria, and exact-content criteria.
- **Human approval as a gate.** Consequential actions pass an `ApprovalGate` (`src/interface/approval.py`) that fails closed on timeout.
- **Skill and plugin lifecycle.** Tools and skills follow a candidate → validated → trusted lifecycle; only trusted skills enter plan prompts. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and in every later goal.
- **Learning from experience.** Successful DAGs are saved (`src/agentic/dag_store.py`) and recalled/adapted to similar goals (`src/agentic/adapt.py`), rather than re-planning from scratch.

Aidon does not claim to outperform other agents; it is an experimental, hackathon-built system. No external benchmarks are reported in the snapshot.

## Method / Architecture

The goal-execution pipeline proceeds in order, from the user's goal to completion.

**1. Mode selection.** The user starts in Plan mode (the default). Ask mode is a guided interview that turns chat answers into a verified spec before planning; an attached spec sheet can provide requirements; Execute mode runs straight through. The same conversation is available in chat, on WhatsApp or Slack, or on the command line.

**2. Goal understanding and interview.** `src/agentic/interview.py` (`InterviewRunner`) interviews the user to fill in missing details. It can start from a message (`start_from_message`), ensure a spec template (`ensure_template`), save a spec (`_save_spec`), and load an attached spec sheet (`load_attached_spec`). If details are missing or the spec is not verified, the agent can re-plan or ask more questions.

**3. Spec verification.** `src/agentic/spec.py` (`Spec`) parses a Markdown sheet (`parse_spec_sheet`), verifies the spec (`verify`), and renders it as a sheet (`spec_sheet`, `spec_sheet_md`). Budget parsing (`_parse_budget`) and `SPEC_SHEET_TEMPLATE` / `PLACEHOLDERS` support the interview flow.

**4. Research and recall.** `src/agentic/research.py` (`Researcher`) fetches web content and returns facts with sources, not model assertions (`fetch`, `research`). Memory recall (`src/memory/memory.py`) provides hybrid retrieval over past episodes and knowledge.

**5. Planning.** `src/agentic/planning.py` (`PlanningMixin`) builds the plan (`_plan`), with memory-query variants (`_memory_query_variants`), memory context (`_memory_context`), research-and-replan (`_research_and_replan`), and failure-lesson notes (`_failure_lessons_note`). `src/agentic/dag.py` (`DAG`) constructs the DAG: `add`, `remove`, `modify`, `reorder`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`. `DagStore` (`src/agentic/dag_store.py`) persists DAGs for recall.

**6. DAG execution.** `src/agentic/dag_executor.py` (`DAGExecutor`) executes the DAG with crash-resume checkpoints (`_checkpoint_key`, `_dag_fingerprint`, `_ensure_identity`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`, `partial_results`, `execute`, `execute_parallel`, `resume`). `src/agentic/plan_run.py` (`PlanRunMixin`) coordinates plan-wide validation, repair, and execution (`_execute_plan`). The `GoalRunner` (`src/agentic/loop.py`) orchestrates the loop: `run`, `_composed_plan`, `_propose_join_step`, `_is_image_edit_goal`, `_backend_name`.

**7. Sandbox execution and verification.** `src/capabilities/sandbox.py` (`Sandbox`) runs commands in an isolated workdir (`run`, `_apply_resource_limits`, `_bwrap_argv`, `_interpreter_exposes`). `src/capabilities/tools.py` (`ToolRegistry`) provides sandbox tools (`call`, `names`). Verification (`src/agentic/verify.py`) checks deliverables with code: `verify_plan`, `check_criterion`, `budget_currency_criteria`, `requested_shopping_item_criteria`, `requested_exact_content_criteria`, plus text extraction (`_extract_pdf_text`, `_extract_office_text`, `_extract_binary_text`) and `read_deliverable`. Only failed steps are repaired, at most 3 attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`).

**8. Human approval.** `src/interface/approval.py` (`ApprovalGate`) asks before any live action (`ask`), with fail-closed behavior on timeout. Approvals can be given via WhatsApp or Slack replies (`approve` / `reject`).

**9. Live execution and rollback.** After approval, only the approved actions execute; failure triggers verification and rollback.

**10. Learning.** DAGs and skills are persisted (`DagStore`, `LifecycleStore` in `src/capabilities/skill_lifecycle.py`: `record_success`, `record_failure`, `record_learn`, `governor_check`). `src/agentic/learn_cycle.py` (`run_learn_cycle`) runs an idle self-improvement cycle over the skill library. `src/agentic/adapt.py` (`adapt_experience`, `adapt_tools_skills`, `generalize_nodes`, `instantiate_template`) adapts saved workflows to new goals. `Governor` (`src/agentic/governor.py`) caps calls, tokens, and learns per conversation.

**Memory and models.** `src/memory/memory.py` (`Memory`) records short-term and episodic memory (`record_stm`, `record_episodic`), recalls (`recall`, `recall_both`, `forget_search`), and promotes episodes to long-term memory (`promote_to_ltm`). `src/memory/stores.py` (`SQLiteFaissStore`, `SQLiteStore`, `QdrantStore`, `make_store`) provides hybrid retrieval over dense and sparse vectors. `src/system/model_client.py` (`HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, `FakeClient`) is the interface to any model behind it. `src/system/config.py` (`Config`) loads configuration; `src/system/runtime.py` (`_make_governor`, `_make_memory`, `make_deep_researcher`, `_run_workspace`, `_run_sandbox`) constructs runtime components; `src/system/main.py` (`main`) is the entry point.

## Evaluation

The snapshot does not report benchmark numbers, accuracy figures, or speed claims. What the snapshot supports is qualitative:

- **Natural-language goal input.** Goals are accepted in chat, WhatsApp, Slack, or the CLI, and the agent can interview to fill in missing details.
- **DAG-based planning.** Plans are represented as DAGs with dependencies, deliverables, and acceptance criteria, not loose lists.
- **Sandbox-first execution.** Work runs in an isolated workdir (Modal, Docker, subprocess, or a VM over SSH) before any live action.
- **Code verification.** Results are verified by code (text extraction, criteria checking), not just model assertions; an optional model second opinion exists but is off by default.
- **Fail-closed approval.** Every consequential action passes through a human approval gate; the card fails closed on timeout.
- **Adaptation.** Successful workflows are saved as DAGs and recalled/adapted to similar goals.
- **Skill lifecycle.** Tools and skills follow a candidate → validated → trusted lifecycle; only trusted skills enter plan prompts.
- **Self-improvement.** An idle learn cycle runs over the skill library.

No measurement of latency, token cost, success rate, or accuracy is reported.

## Limitations

- **Experimental status.** The codebase was written from scratch during a 10-day hackathon and is still under active development; not all planned agentic capabilities are implemented yet.
- **No benchmarks.** The snapshot gives no quantitative evaluation; capability claims are qualitative.
- **Plan validation not fully deterministic.** A roadmap item lists "Deterministic plan validation" (a canonical plan format plus a cross-file validator so plan, ledger, and deliverables agree by code before approval) as not yet built.
- **Live toolset incomplete.** A dedicated live toolset as a subsystem does not yet exist; individual live tools exist (YouTube, webcam).
- **Procedural 3D game-asset generation incomplete.** Cube, sphere, and cylinder primitives exist; arbitrary crate/chair/sword meshes do not.
- **Sandbox backend spike pending.** A Tier-2 backend behind the isolation seam is a spike; bubblewrap remains default until probes say otherwise.
- **Biological Simulation Layer not built.** The fruit-fly connectome / reinforcement-learning / emergent-decision-making direction is an open research question, not an implemented capability.
- **External integrations require credentials.** Tavily/SearXNG, YouTube Data API, Gmail API, Slack API, Playwright MCP, Three.js/vrm, etc. require their own local configuration or credentials when used.
- **Data sent to providers.** If Modal is selected, the configured sandbox workdir is sent to Modal; Fish Audio, Gmail, and Slack also send the data required for their features to their providers.

## Conclusion

Aidon is an experimental, hackathon-built autonomous agent that takes a natural-language goal, interviews when needed, plans as a DAG, executes in a sandbox, verifies with code, and only then asks a human to approve live actions. Its contribution is a coherent design for safe, verifiable goal execution: sandbox-first execution, code-based verification, fail-closed approval, and DAG-based learning and adaptation. It is not yet a production system; the snapshot reports no benchmarks, and several roadmap items remain unbuilt.

## References

- Aidon README (`README.md`): project overview, hackathon framing, four capabilities, models and supporting stack, layout, roadmap.
- Aidon source tree (`src/`): `agentic/`, `capabilities/`, `interface/`, `memory/`, `social/`, `system/` — group layout and module structure.
- Aidon core structure snapshot: signatures and imports for `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, `src/interface/approval.py`.
- Aidon documentation guides (as listed in the README): FEATURES, INSTALLATION, CONFIGURATION, USAGE, SECURITY, ARCHITECTURE, ROADMAP.
- Aidon repository: OppaAI/Aidon (commit 5ecbbdec, 2026-11-04), Apache-2.0, experimental.